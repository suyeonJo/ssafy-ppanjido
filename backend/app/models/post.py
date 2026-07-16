from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(primary_key=True)

    # 익명 작성자
    author_name: Mapped[str]
    password: Mapped[str]  # 수정·삭제용 비밀번호 (평문 저장)

    title: Mapped[str] = mapped_column(index=True)
    category: Mapped[str] = mapped_column(index=True)  # 자유게시판/맛집추천/...
    content: Mapped[str]
    thumbnail: Mapped[str | None] = mapped_column(default=None)  # 이모지 🥐

    # 집계·카운터
    views: Mapped[int] = mapped_column(default=0)
    likes: Mapped[int] = mapped_column(default=0)          # 추천수
    comments_count: Mapped[int] = mapped_column(default=0)  # 댓글에서 파생

    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(primary_key=True)

    post_id: Mapped[int] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE"), index=True
    )

    # 익명 작성자
    author_name: Mapped[str]
    password: Mapped[str]  # 수정·삭제용 비밀번호 (평문 저장)

    content: Mapped[str]

    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )