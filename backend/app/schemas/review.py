from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ReviewBase(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


class ReviewCreate(ReviewBase):
    """리뷰 작성 요청. 프론트 리뷰 작성 폼(별점+텍스트+비밀번호)에 대응."""

    author_name: str = Field(min_length=1, max_length=20)
    password: str = Field(min_length=1)  # 평문으로 받아서 서버가 해싱
    rating: int = Field(ge=1, le=5)      # 1~5 범위 강제
    content: str = Field(min_length=1)


class ReviewUpdate(ReviewBase):
    """리뷰 수정 요청. PostUpdate와 동일하게 비밀번호로 본인 확인.

    작성자명은 신원이므로 수정 불가 — 별점·내용만 고친다.
    """

    password: str = Field(min_length=1)
    rating: int = Field(ge=1, le=5)
    content: str = Field(min_length=1)


class ReviewOut(ReviewBase):
    """리뷰 응답. password는 절대 포함하지 않음."""

    id: int
    author_name: str
    rating: int
    content: str
    created_at: datetime