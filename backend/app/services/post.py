from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.post import Comment, Post
from app.schemas.post import (
    CommentCreate,
    CommentUpdate,
    PostCreate,
    PostUpdate,
)


class PasswordMismatch(Exception):
    """비밀번호 불일치. 라우터에서 403으로 변환."""


# ========== 게시글 ==========

def get_posts(
    db: Session,
    *,
    category: str | None = None,
    keyword: str | None = None,
    page: int = 1,
    per_page: int = 3,
) -> tuple[list[Post], int]:
    """게시글 목록 (카테고리·검색 필터 + 페이지네이션).

    프론트 filteredPosts + paginatedPosts 로직을 서버로 옮긴 것.
    (게시글 목록, 필터링된 전체 개수)를 함께 반환.
    """
    stmt = select(Post)

    if category and category != "전체":
        stmt = stmt.where(Post.category == category)

    if keyword:
        like = f"%{keyword}%"
        stmt = stmt.where(
            Post.title.ilike(like)
            | Post.author_name.ilike(like)
            | Post.content.ilike(like)
        )

    # 필터 적용된 전체 개수 (페이지 계산용)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))

    # 최신순 + 페이지 슬라이스
    stmt = (
        stmt.order_by(Post.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    posts = list(db.scalars(stmt).all())

    return posts, total


def get_post(db: Session, post_id: int) -> Post | None:
    return db.get(Post, post_id)


def create_post(db: Session, payload: PostCreate) -> Post:
    post = Post(
        author_name=payload.author_name,
        password=hash_password(payload.password),
        title=payload.title,
        category=payload.category,
        content=payload.content,
        thumbnail=payload.thumbnail,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


def increment_views(db: Session, post: Post) -> None:
    """상세 조회 시 조회수 +1."""
    post.views += 1
    db.commit()


def like_post(db: Session, post: Post) -> Post:
    """추천수 +1."""
    post.likes += 1
    db.commit()
    db.refresh(post)
    return post


def update_post(db: Session, post: Post, payload: PostUpdate) -> Post:
    if not verify_password(payload.password, post.password):
        raise PasswordMismatch

    post.title = payload.title
    post.category = payload.category
    post.content = payload.content
    post.thumbnail = payload.thumbnail
    db.commit()
    db.refresh(post)
    return post


def delete_post(db: Session, post: Post, password: str) -> None:
    if not verify_password(password, post.password):
        raise PasswordMismatch

    db.delete(post)  # comments는 CASCADE로 함께 삭제됨
    db.commit()

# ========== 댓글 ==========

def get_comments_by_post(db: Session, post_id: int) -> list[Comment]:
    """특정 게시글의 댓글 목록 (오래된 순)."""
    stmt = (
        select(Comment)
        .where(Comment.post_id == post_id)
        .order_by(Comment.created_at.asc())
    )
    return list(db.scalars(stmt).all())


def create_comment(
    db: Session, post: Post, payload: CommentCreate
) -> Comment:
    comment = Comment(
        post_id=post.id,
        author_name=payload.author_name,
        password=hash_password(payload.password),
        content=payload.content,
    )
    db.add(comment)

    _recalculate_comment_count(db, post)  # 게시글의 댓글 수 갱신

    db.commit()
    db.refresh(comment)
    return comment


def update_comment(
    db: Session, comment: Comment, payload: CommentUpdate
) -> Comment:
    if not verify_password(payload.password, comment.password):
        raise PasswordMismatch

    comment.content = payload.content
    db.commit()
    db.refresh(comment)
    return comment


def delete_comment(db: Session, comment: Comment, password: str) -> None:
    if not verify_password(password, comment.password):
        raise PasswordMismatch

    post = db.get(Post, comment.post_id)
    db.delete(comment)
    _recalculate_comment_count(db, post)  # 삭제 후 댓글 수 갱신
    db.commit()


def get_comment(db: Session, comment_id: int) -> Comment | None:
    return db.get(Comment, comment_id)


def _recalculate_comment_count(db: Session, post: Post) -> None:
    """게시글의 comments_count 재계산."""
    db.flush()  # 미확정 변경(추가/삭제)을 세션에 반영
    count = db.scalar(
        select(func.count())
        .select_from(Comment)
        .where(Comment.post_id == post.id)
    )
    post.comments_count = count