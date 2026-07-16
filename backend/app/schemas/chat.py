from typing import Literal

from pydantic import BaseModel, Field
from app.schemas.place import PlaceOut


District = Literal[
    "동구",
    "중구",
    "서구",
    "유성구",
    "대덕구",
]


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(
        min_length=1,
        max_length=2000,
    )


class ChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=500,
    )

    district: District | None = None

    bakery_type: str | None = Field(
        default=None,
        max_length=50,
    )

    history: list[HistoryMessage] = Field(
        default_factory=list,
        max_length=10,
    )


class ChatResponse(BaseModel):
    answer: str
    district: District | None = None
    bakery_type: str | None = None
 
    # 답변에 사용된 빵집 목록.
    # 프론트에서 카드 UI / 지도 마커로 활용.
    places: list[PlaceOut] = []