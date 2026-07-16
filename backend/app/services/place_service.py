# app/services/place_service.py
import random

from sqlalchemy import or_, and_, select
from sqlalchemy.orm import Session, selectinload

from app.models.place import Menu, Place
from app.schemas.place import PlaceCreate
from app.utils.constants import (
    SEARCH_LIMIT,
    SUNGSIMDANG_LAT,
    SUNGSIMDANG_LNG,
    SUNGSIMDANG_NAME,
    ZOOM_ALL,
    ZOOM_DISTRICT,
)


# ==============================
# 기본 CRUD
# ==============================
def get_place(db: Session, place_id: int) -> Place | None:
    return db.get(Place, place_id)


def create_place(db: Session, payload: PlaceCreate) -> Place:
    place = Place(**payload.model_dump())
    db.add(place)
    db.commit()
    db.refresh(place)
    return place


def _all_places_with_menus(db: Session) -> list[Place]:
    """menus까지 한 번에 로드 (N+1 쿼리 방지)."""
    stmt = select(Place).options(selectinload(Place.menus))
    return list(db.scalars(stmt).all())


# ==============================
# 1. 검색 (이름 -> 메뉴 순서로 매칭)
# ==============================
def _name_score(name: str, q: str) -> int:
    """연관도 점수: 완전일치 > 접두일치 > 부분일치."""
    name = name.lower()
    if name == q:
        return 100
    if name.startswith(q):
        return 80
    if q in name:
        return 60
    return 0

def _menu_score(place: Place, q: str) -> int:
    """대표 메뉴들 중 최고 점수. 앞쪽(position 낮은) 메뉴일수록 가산점."""
    best = 0
    for m in place.menus:
        s = _name_score(m.name, q)
        if s:
            s += max(0, 10 - m.position)  # 대표 메뉴(position 0)에 +10
            best = max(best, s)
    return best

def _weighted_sample(items: list[tuple[Place, int]], k: int) -> list[Place]:
    """점수 가중 랜덤 비복원 샘플링. 점수 높을수록 잘 뽑히지만 낮아도 기회 있음."""
    pool = list(items)
    picked = []

    while pool and len(picked) < k:
        weights = [score * ((p.rating or 0) ** 2 + 1) for p, score in pool]
        chosen = random.choices(pool, weights=weights, k=1)[0]
        picked.append(chosen[0])
        pool.remove(chosen)

    return picked

def search_places(db: Session, q: str) -> tuple[str, Place | None, list[Place]]:
    """검색어로 빵집 탐색.

    반환: (match_type, center_place, results)
    - 이름 매칭: 상한 내 전부 포함. 연관도 그룹 순서는 고정,
      같은 그룹 내 순서(=지도 중심)는 균등 랜덤
    - 메뉴 매칭: 남은 슬롯을 점수x별점 가중 랜덤 샘플링
    - 둘 다 없으면 ("none", None, [])
    """
    q = (q or "").strip().lower()
    if not q:
        return "none", None, []

    places = _all_places_with_menus(db)

    name_hits = []  # (place, name_score)
    menu_hits = []  # (place, menu_score)

    for p in places:
        name_s = _name_score(p.name, q)
        if name_s > 0:
            name_hits.append((p, name_s))
            continue  # 이름 매칭된 가게는 메뉴 풀에서 제외 (중복 방지)

        menu_s = _menu_score(p, q)
        if menu_s > 0:
            menu_hits.append((p, menu_s))

    if not name_hits and not menu_hits:
        return "none", None, []

    # 1) 이름 매칭: 연관도 그룹 순서는 고정, 그룹 내부는 균등 랜덤 셔플
    name_hits.sort(key=lambda x: -x[1])  # name_score desc

    ordered = []
    i = 0
    while i < len(name_hits):
        j = i
        while j < len(name_hits) and name_hits[j][1] == name_hits[i][1]:
            j += 1

        group = [p for p, _ in name_hits[i:j]]
        random.shuffle(group)  # 별점 무관, 같은 연관도 지점끼리 균등 랜덤
        ordered += group
        i = j

    results = ordered[:SEARCH_LIMIT]

    # 2) 남은 슬롯: 메뉴 매칭에서 가중 랜덤으로 채움
    remaining = SEARCH_LIMIT - len(results)
    if remaining > 0 and menu_hits:
        results += _weighted_sample(menu_hits, remaining)

    match_type = "name" if name_hits else "menu"
    return match_type, results[0], results


# ==============================
# 2. 구역 필터
# ==============================
def _find_sungsimdang(db: Session) -> Place | None:
    """DB에서 성심당(본점 우선) 조회. 없으면 None -> 상수 좌표 사용."""
    # 1단계: 위도, 경도로 조회
    stmt_by_coords = (
        select(Place)
        .where(
            Place.latitude == SUNGSIMDANG_LAT,
            Place.longitude == SUNGSIMDANG_LNG
        )
    )
    place = db.scalars(stmt_by_coords).first()
    if place:
        return place

    # 2단계: 위/경도로 못 찾았을 경우 이름 기반 조회 (본점 우선)
    stmt_by_name = (
        select(Place)
        .where(Place.name.contains(SUNGSIMDANG_NAME))
    )
    return db.scalars(stmt_by_name).first()

def _pick_weighted_random(places: list[Place]) -> Place | None:
    """별점 가중 랜덤 선택. 별점 높을수록 잘 뽑히지만 낮아도 확률 0은 아님."""
    candidates = [
        p for p in places
        if p.latitude is not None and p.longitude is not None
    ]
    if not candidates:
        return None

    # rating² 로 고평점 쏠림 + 베이스 1점으로 저평점/무평점도 당첨 가능
    weights = [(p.rating or 0) ** 2 + 1 for p in candidates]
    return random.choices(candidates, weights=weights, k=1)[0]

def filter_places(
    db: Session,
    district: str | None,
    bakery_type: str | None,
) -> tuple[str, float, float, int, int | None, list[Place]]:
    """구역/종류 필터.

    반환: (district, center_lat, center_lng, zoom, center_place_id, results)
    - 둘 다 "전체"/None: 전 지역 + 성심당 본점 중심 (ZOOM_ALL)
    - 조건 있음: (구 일치 OR 종류 일치) 빵집들 + 좌표 평균점 중심 (ZOOM_DISTRICT)
    """
    district_active = bool(district) and district != "전체"
    type_active = bool(bakery_type) and bakery_type != "전체"

    # 1) 필터 없음 → 기존 초기 상태 로직 그대로
    if not district_active and not type_active:
        results = _all_places_with_menus(db)
        ssd = _find_sungsimdang(db)
        if ssd and ssd.latitude and ssd.longitude:
            return "전체", ssd.latitude, ssd.longitude, ZOOM_ALL, ssd.id, results
        return "전체", SUNGSIMDANG_LAT, SUNGSIMDANG_LNG, ZOOM_ALL, None, results

    # 2) 활성화된 조건만 모아 OR 결합
    conditions = []

    if district_active:
        conditions.append(Place.district == district)

    if type_active:
        pattern = f"%{bakery_type}%"
        conditions.append(
            Place.id.in_(
                select(Menu.place_id).where(Menu.name.ilike(pattern))
            )
        )

    stmt = (
        select(Place)
        .where(*conditions)
        .options(selectinload(Place.menus))
    )
    results = list(db.scalars(stmt).all())

    # 3) 대표 가게 = 별점 가중 랜덤 → 이 가게가 지도 중심
    picked = _pick_weighted_random(results)

    label = district if district_active else "전체"

    if picked:
        return label, picked.latitude, picked.longitude, ZOOM_DISTRICT, picked.id, results

    # 좌표 있는 가게가 하나도 없을 때 폴백
    return label, SUNGSIMDANG_LAT, SUNGSIMDANG_LNG, ZOOM_DISTRICT, None, results

# ==============================
# 3. Chatbot을 위한 place
# ==============================
def search_places_for_chat(
    db: Session,
    district: str | None,
    keyword: str | None,
    limit: int = 8,
) -> list[Place]:
    """챗봇 컨텍스트 주입용 빵집 검색.
 
    - district: 구 단위 필터 (None이면 대전 전체)
    - keyword: 메뉴명 또는 가게명 부분 일치 (None이면 필터 없음)
    - 정렬: 평점 desc -> 리뷰 수 desc
    """
    stmt = select(Place).options(
        selectinload(Place.menus),
    )
 
    if district:
        stmt = stmt.where(Place.district == district)
 
    if keyword:
        pattern = f"%{keyword}%"
        stmt = (
            stmt.join(Place.menus, isouter=True)
            .where(
                or_(
                    Menu.name.ilike(pattern),
                    Place.name.ilike(pattern),
                )
            )
            .distinct()
        )
 
    stmt = (
        stmt.order_by(
            Place.rating.desc(),
            Place.review_count.desc(),
        )
        .limit(limit)
    )
 
    return list(db.scalars(stmt).all())