# app/models/place.py
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Place(Base):
    __tablename__ = "places"

    id: Mapped[int] = mapped_column(primary_key=True)

    # --- 기본 정보 ---
    name: Mapped[str] = mapped_column(String(100), index=True)      # 상호명
    district: Mapped[str] = mapped_column(String(20), index=True)   # 지역(구)
    address: Mapped[str | None] = mapped_column(String(200))        # 도로명주소
    jibun_address: Mapped[str | None] = mapped_column(String(200))  # 지번주소
    phone: Mapped[str | None] = mapped_column(String(20))           # 전화번호

    # --- 빵집 유형 (["종합 베이커리", "소금빵", ...]) ---
    # SQLite에선 JSON이 텍스트로 저장됨. 파이썬에선 list[str]로 자동 변환됨.
    types: Mapped[list[str]] = mapped_column(JSON, default=list)

    # --- 지도 표시용 ---
    marker_icon: Mapped[str | None] = mapped_column(String(10), default=None)  # 이모지 🥐
    # 지금 프론트는 안 쓰지만 실제 지도 연동 대비. 없으면 None.
    latitude: Mapped[float | None] = mapped_column(default=None)   # 위도
    longitude: Mapped[float | None] = mapped_column(default=None)  # 경도
    area: Mapped[float | None] = mapped_column(default=None)       # 면적(㎡)

    # --- 크롤링 원본 평점 (변하지 않는 기준값) ---
    # 네이버 등에서 수집한 원본 별점. 몇 명이 준 평점인지는 모르므로
    # 가중치 W(=가상 인원수)로 취급해 우리 리뷰와 가중 평균한다.
    # 0 이면 "원본 평점 없음" → 우리 리뷰 순수 평균을 rating으로 사용.
    base_rating: Mapped[float] = mapped_column(default=0.0)

    # --- 집계 캐시 (base_rating + 우리 리뷰에서 파생) ---
    # 화면에 표시되는 최종 별점. 리뷰 추가/삭제 시 재계산됨.
    rating: Mapped[float] = mapped_column(default=0.0)  # 최종 별점
    review_count: Mapped[int] = mapped_column(default=0)  # 우리 리뷰 개수

    # --- 메타 ---
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    # 대표 메뉴 (1:N)
    menus: Mapped[list["Menu"]] = relationship(
        back_populates="place",
        cascade="all, delete-orphan",
        order_by="Menu.position",
    )

    def __repr__(self) -> str:
        return f"<Place id={self.id} name={self.name!r} rating={self.rating}>"


class Menu(Base):
    """업체의 대표 메뉴 (CSV의 쉼표 구분 문자열을 행 단위로 정규화)."""

    __tablename__ = "menus"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    place_id: Mapped[int] = mapped_column(
        ForeignKey("places.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(100))              # 메뉴명
    position: Mapped[int] = mapped_column(Integer, default=0)   # 노출 순서 (0 = 대표)

    place: Mapped["Place"] = relationship(back_populates="menus")

    def __repr__(self) -> str:
        return f"<Menu id={self.id} place_id={self.place_id} name={self.name!r}>"