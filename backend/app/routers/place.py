# app/routers/place.py
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.place import (
    MapCenter,
    PlaceCreate,
    PlaceFilterResponse,
    PlaceOut,
    PlaceSearchResponse,
)
from app.services import place_service
from app.utils.constants import ZOOM_SEARCH_MENU, ZOOM_SEARCH_NAME

router = APIRouter(prefix="/places", tags=["places"])

# 주의: /search, /filter 같은 고정 경로는 /{place_id}보다 위에 선언해야 함.
# 아래에 두면 "search"가 place_id로 해석돼 422가 남.


@router.get("/search", response_model=PlaceSearchResponse)
def search_places(
    q: str = Query(..., min_length=1, description="빵집 이름 또는 메뉴 키워드"),
    db: Session = Depends(get_db),
):
    """검색: 이름 매칭 우선, 없으면 메뉴 매칭. 연관도 상위 5개 반환.

    - 이름 매칭: center = 연관도 1위 가게 (지도를 여기로 이동)
    - 메뉴 매칭: center = 결과 중 랜덤 1곳
    """
    match_type, center_place, results = place_service.search_places(db, q)

    center = None
    if center_place and center_place.latitude and center_place.longitude:
        center = MapCenter(
            latitude=center_place.latitude,
            longitude=center_place.longitude,
            zoom=ZOOM_SEARCH_NAME if match_type == "name" else ZOOM_SEARCH_MENU,
            place_id=center_place.id,
        )

    return PlaceSearchResponse(match_type=match_type, center=center, results=results)


@router.get("/filter", response_model=PlaceFilterResponse)
def filter_places(
    district: str = Query("전체", description="구 이름 또는 '전체'"),
    bakery_type: str | None = Query(default="전체"),
    db: Session = Depends(get_db),
):
    """구역 필터.

    - district=전체: 전 지역 + 성심당 본점 중심 (줌아웃)
    - district=대덕구 등: 해당 구 빵집 + 구 중심점 (줌아웃)
    """
    name, lat, lng, zoom, center_id, results = place_service.filter_places(
        db, district, bakery_type
    )
    return PlaceFilterResponse(
        district=name,
        center=MapCenter(
            latitude=lat, longitude=lng, zoom=zoom, place_id=center_id
        ),
        results=results,
    )


@router.get("/{place_id}", response_model=PlaceOut)
def get_place(place_id: int, db: Session = Depends(get_db)):
    place = place_service.get_place(db, place_id)
    if place is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="빵집을 찾을 수 없습니다."
        )
    return place


@router.post("", response_model=PlaceOut, status_code=status.HTTP_201_CREATED)
def create_place(payload: PlaceCreate, db: Session = Depends(get_db)):
    return place_service.create_place(db, payload)
