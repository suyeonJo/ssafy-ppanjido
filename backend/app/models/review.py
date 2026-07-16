from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True)

    # 어느 빵집의 리뷰인지 (필수 연결)
    place_id: Mapped[int] = mapped_column(
        ForeignKey("places.id", ondelete="CASCADE"), index=True
    )

    # 익명 작성자
    author_name: Mapped[str]
    password: Mapped[str]  # 수정·삭제용 비밀번호 (팀 결정에 따라 평문 저장)

    rating: Mapped[int]  # 1~5
    content: Mapped[str]

    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )