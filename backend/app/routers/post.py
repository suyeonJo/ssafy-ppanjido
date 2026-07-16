import math

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.post import (
    CommentCreate,
    CommentOut,
    CommentUpdate,
    PostCreate,
    PostDetail,
    PostListItem,
    PostPage,
    PostUpdate,
)
from app.services import post as post_service
from app.services.post import PasswordMismatch

router = APIRouter(prefix="/posts", tags=["posts"])


# ---------- 공통 의존성 ----------

def get_post_or_404(post_id: int, db: Session = Depends(get_db)):
    """게시글을 조회하고, 없으면 404. 여러 엔드포인트가 공유."""
    post = post_service.get_post(db, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="게시글을 찾을 수 없습니다.",
        )
    return post


def get_comment_or_404(comment_id: int, db: Session = Depends(get_db)):
    comment = post_service.get_comment(db, comment_id)
    if comment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="댓글을 찾을 수 없습니다.",
        )
    return comment


# ---------- 게시글 ----------

@router.get("", response_model=PostPage)
def list_posts(
    category: str | None = None,
    keyword: str | None = None,
    page: int = 1,
    per_page: int = 3,
    db: Session = Depends(get_db),
):
    posts, total = post_service.get_posts(
        db, category=category, keyword=keyword, page=page, per_page=per_page
    )
    total_pages = max(1, math.ceil(total / per_page))
    return PostPage(
        items=posts, total=total, page=page, total_pages=total_pages
    )


@router.get("/{post_id}", response_model=PostDetail)
def get_post(post=Depends(get_post_or_404), db: Session = Depends(get_db)):
    post_service.increment_views(db, post)  # 상세 조회 시 조회수 +1
    return post


@router.post("", response_model=PostDetail, status_code=status.HTTP_201_CREATED)
def create_post(payload: PostCreate, db: Session = Depends(get_db)):
    return post_service.create_post(db, payload)


@router.put("/{post_id}", response_model=PostDetail)
def update_post(
    payload: PostUpdate,
    post=Depends(get_post_or_404),
    db: Session = Depends(get_db),
):
    try:
        return post_service.update_post(db, post, payload)
    except PasswordMismatch:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="비밀번호가 일치하지 않습니다.",
        )


@router.post("/{post_id}/like", response_model=PostDetail)
def like_post(post=Depends(get_post_or_404), db: Session = Depends(get_db)):
    return post_service.like_post(db, post)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(
    password: str,
    post=Depends(get_post_or_404),
    db: Session = Depends(get_db),
):
    try:
        post_service.delete_post(db, post, password)
    except PasswordMismatch:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="비밀번호가 일치하지 않습니다.",
        )


# ---------- 댓글 ----------

@router.get("/{post_id}/comments", response_model=list[CommentOut])
def list_comments(post_id: int, db: Session = Depends(get_db)):
    return post_service.get_comments_by_post(db, post_id)


@router.post(
    "/{post_id}/comments",
    response_model=CommentOut,
    status_code=status.HTTP_201_CREATED,
)
def create_comment(
    payload: CommentCreate,
    post=Depends(get_post_or_404),
    db: Session = Depends(get_db),
):
    return post_service.create_comment(db, post, payload)


@router.put("/comments/{comment_id}", response_model=CommentOut)
def update_comment(
    payload: CommentUpdate,
    comment=Depends(get_comment_or_404),
    db: Session = Depends(get_db),
):
    try:
        return post_service.update_comment(db, comment, payload)
    except PasswordMismatch:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="비밀번호가 일치하지 않습니다.",
        )


@router.delete(
    "/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_comment(
    password: str,
    comment=Depends(get_comment_or_404),
    db: Session = Depends(get_db),
):
    try:
        post_service.delete_comment(db, comment, password)
    except PasswordMismatch:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="비밀번호가 일치하지 않습니다.",
        )