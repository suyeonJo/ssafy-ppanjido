from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.review import ReviewCreate, ReviewOut, ReviewUpdate
from app.services import review as review_service
from app.services.post import PasswordMismatch

router = APIRouter(prefix="/places/{place_id}/reviews", tags=["reviews"])


@router.get("", response_model=list[ReviewOut])
def list_reviews(place_id: int, db: Session = Depends(get_db)):
    return review_service.get_reviews_by_place(db, place_id)


@router.post("", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def create_review(
    place_id: int, payload: ReviewCreate, db: Session = Depends(get_db)
):
    review = review_service.create_review(db, place_id, payload)
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="빵집을 찾을 수 없습니다.",
        )
    return review


@router.put("/{review_id}", response_model=ReviewOut)
def update_review(
    place_id: int,
    review_id: int,
    payload: ReviewUpdate,
    db: Session = Depends(get_db),
):
    try:
        review = review_service.update_review(db, place_id, review_id, payload)
    except PasswordMismatch:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="비밀번호가 일치하지 않습니다.",
        )
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="리뷰를 찾을 수 없습니다.",
        )
    return review


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(
    place_id: int,
    review_id: int,
    password: str,
    db: Session = Depends(get_db),
):
    try:
        deleted = review_service.delete_review(db, place_id, review_id, password)
    except PasswordMismatch:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="비밀번호가 일치하지 않습니다.",
        )
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="리뷰를 찾을 수 없습니다.",
        )