# scripts/seed_places.py
"""크롤링 결과 CSV(data_result.csv)를 places/menus 테이블에 적재.

실행 (backend 루트에서):
    python -m scripts.seed_places

방침: truncate & load — 실행할 때마다 기존 places/menus를 비우고 새로 넣음.
크롤링 결과가 갱신되면 이 스크립트만 재실행하면 됨.
"""

import math
from pathlib import Path

import pandas as pd

from app.core.database import Base, SessionLocal, engine, Session
from app.models.place import Menu, Place
from app.utils.classify import classify_types, pick_marker_icon

CSV_PATH = Path("data") / "data_result.csv"
ENCODING = "utf-8-sig"


def clean_phone(val) -> str | None:
    """CSV에서 float으로 읽힌 전화번호 복원. 426337749.0 -> '0426337749'"""
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return None
    s = str(val).strip()
    if not s or s.lower() == "nan":
        return None
    # float 표기 제거
    if s.endswith(".0"):
        s = s[:-2]
    s = s.replace("-", "").replace(" ", "")
    if not s.isdigit():
        return None
    # 앞자리 0 소실 복원 (042..., 010... 은 CSV에서 42..., 10... 으로 저장됨)
    if not s.startswith("0"):
        s = "0" + s
    return s


def clean_str(val) -> str | None:
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return None
    s = str(val).strip()
    return s if s and s.lower() != "nan" else None


def clean_float(val, default=None):
    try:
        f = float(val)
        return default if math.isnan(f) else f
    except (TypeError, ValueError):
        return default


def parse_menus(val) -> list[str]:
    """'명인 팥빵, 고구마 찰빵, 소금빵' -> ['명인 팥빵', '고구마 찰빵', '소금빵']"""
    s = clean_str(val)
    if not s:
        return []
    seen, result = set(), []
    for name in (m.strip() for m in s.split(",")):
        if name and name not in seen:
            seen.add(name)
            result.append(name)
    return result


def seed_places(db: Session) -> tuple[int, int]:
    """CSV -> Place/Menu 적재. (places 수, menus 수) 반환.
    세션 관리(commit/rollback/close)는 호출자 책임."""
    if not CSV_PATH.exists():
        raise SystemExit(f"CSV가 없음: {CSV_PATH.resolve()}")

    df = pd.read_csv(CSV_PATH, encoding=ENCODING)
    print(f"CSV 로드: {len(df)}건")

    # truncate: 기존 데이터 제거 (menus가 FK라 먼저)
    deleted_menus = db.query(Menu).delete()
    deleted_places = db.query(Place).delete()
    print(f"기존 데이터 삭제: places {deleted_places}건, menus {deleted_menus}건")

    n_menus = 0
    for _, row in df.iterrows():
        menu_names = parse_menus(row.get("대표 메뉴"))
        place = Place(
            name=clean_str(row.get("상호명")) or "(이름없음)",
            district=clean_str(row.get("구")) or "",
            address=clean_str(row.get("도로명주소")),
            jibun_address=clean_str(row.get("지번주소")),
            phone=clean_phone(row.get("전화번호")),
            latitude=clean_float(row.get("위도")),
            longitude=clean_float(row.get("경도")),
            area=clean_float(row.get("면적(㎡)")),
            # 크롤링 별점: base_rating(원본 보존, 가중평균의 기준) + rating(초기 표시값)
            base_rating=clean_float(row.get("별점"), default=0.0),
            rating=clean_float(row.get("별점"), default=0.0),
            types=classify_types(menu_names),
            marker_icon=pick_marker_icon(),
            menus=[Menu(name=m, position=i) for i, m in enumerate(menu_names)],
        )
        n_menus += len(menu_names)
        db.add(place)

    print(f"적재 준비 완료: places {len(df)}건, menus {n_menus}건")
    return len(df), n_menus


if __name__ == "__main__":
    # 단독 실행 시에만: 테이블 보장 + 세션 생성 + commit
    from app.core.database import Base, SessionLocal, engine

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        n_places, n_menus = seed_places(db)
        db.commit()
        print(f"적재 완료: places {n_places}건, menus {n_menus}건")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
