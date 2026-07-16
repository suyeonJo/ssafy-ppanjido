# app/schemas/place.py
from typing import Literal

from pydantic import BaseModel, ConfigDict


# ---------- 메뉴 ----------
class MenuOut(BaseModel):
    id: int
    name: str
    position: int

    model_config = ConfigDict(from_attributes=True)


# ---------- 빵집 ----------
class PlaceOut(BaseModel):
    id: int
    name: str
    district: str
    address: str | None = None
    jibun_address: str | None = None
    phone: str | None = None
    types: list[str] = []
    marker_icon: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    area: float | None = None
    rating: float
    review_count: int
    menus: list[MenuOut] = []

    model_config = ConfigDict(from_attributes=True)


class PlaceCreate(BaseModel):
    name: str
    district: str
    address: str | None = None
    jibun_address: str | None = None
    phone: str | None = None
    types: list[str] = []
    marker_icon: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    area: float | None = None
    rating: float = 0.0


# ---------- 지도 응답 ----------
class MapCenter(BaseModel):
    """프론트가 지도를 이동/줌할 때 쓰는 힌트."""
    latitude: float
    longitude: float
    zoom: int
    place_id: int | None = None  # 특정 가게 중심이면 그 id (구 중심점 등이면 None)


class PlaceSearchResponse(BaseModel):
    """검색 응답.
    - match_type="name": 빵집 이름 매칭 -> center는 첫 번째(연관도 1위) 가게
    - match_type="menu": 메뉴 매칭 -> center는 결과 중 랜덤 1곳
    - match_type="none": 매칭 없음 -> center=None, results=[]
    """
    match_type: Literal["name", "menu", "none"]
    center: MapCenter | None = None
    results: list[PlaceOut] = []


class PlaceFilterResponse(BaseModel):
    """구역 필터 응답.
    - district="전체": 전 지역 반환, center는 성심당 본점
    - 그 외: 해당 구 반환, center는 구 소속 빵집들의 중심점(줌아웃)
    """
    district: str
    center: MapCenter
    results: list[PlaceOut] = []
