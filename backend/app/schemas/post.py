from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PostBase(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


# ---------- 댓글 ----------

class CommentCreate(PostBase):
    author_name: str = Field(min_length=1, max_length=20)
    password: str = Field(min_length=1)
    content: str = Field(min_length=1)


class CommentOut(PostBase):
    id: int
    post_id: int
    author_name: str
    content: str
    created_at: datetime


# ---------- 게시글 ----------

class PostCreate(PostBase):
    author_name: str = Field(min_length=1, max_length=20)
    password: str = Field(min_length=1)
    title: str = Field(min_length=1, max_length=100)
    category: str
    content: str = Field(min_length=1)
    thumbnail: str | None = None


class PostListItem(PostBase):
    """목록용 — content 없이 요약 정보만."""

    id: int
    title: str
    category: str
    author_name: str
    thumbnail: str | None
    views: int
    likes: int
    comments_count: int
    created_at: datetime


class PostDetail(PostListItem):
    """상세용 — 목록 필드 + 본문."""

    content: str


class PostPage(PostBase):
    """페이지네이션 응답 — 목록 + 전체 개수."""

    items: list[PostListItem]
    total: int
    page: int
    total_pages: int

# ---------- 수정 요청 ----------

class PostUpdate(PostBase):
    """게시글 수정. 비밀번호로 본인 확인."""

    password: str = Field(min_length=1)
    title: str = Field(min_length=1, max_length=100)
    category: str
    content: str = Field(min_length=1)
    thumbnail: str | None = None


class CommentUpdate(PostBase):
    password: str = Field(min_length=1)
    content: str = Field(min_length=1)