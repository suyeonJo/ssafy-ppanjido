from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.place import Place
from app.models.review import Review
from app.schemas.review import ReviewCreate, ReviewUpdate
from app.services.post import PasswordMismatch  # 공용 예외 재사용 (라우터에서 403 변환)


def get_reviews_by_place(db: Session, place_id: int) -> list[Review]:
    """특정 빵집의 리뷰 목록 (최신순)."""
    stmt = (
        select(Review)
        .where(Review.place_id == place_id)
        .order_by(Review.created_at.desc())
    )
    return list(db.scalars(stmt).all())


def create_review(db: Session, place_id: int, payload: ReviewCreate) -> Review:
    place = db.get(Place, place_id)
    if place is None:
        return None  # 라우터에서 404 처리

    review = Review(
        place_id=place_id,
        author_name=payload.author_name,
        password=hash_password(payload.password),
        rating=payload.rating,
        content=payload.content,
    )
    db.add(review)

    # --- place 집계 갱신 ---
    # 이 빵집의 리뷰 개수와 평균 별점을 다시 계산해 place에 반영.
    _recalculate_place_rating(db, place)

    db.commit()
    db.refresh(review)
    return review


def update_review(
    db: Session, place_id: int, review_id: int, payload: ReviewUpdate
) -> Review | None:
    """리뷰 수정. 비밀번호 확인 후 별점·내용 갱신 + 평점 재계산."""
    review = db.get(Review, review_id)
    if review is None or review.place_id != place_id:
        return None  # 라우터에서 404 처리
    if not verify_password(payload.password, review.password):
        raise PasswordMismatch

    review.rating = payload.rating
    review.content = payload.content

    # 별점이 바뀌었을 수 있으므로 가중 평균 캐시 재계산
    place = db.get(Place, place_id)
    _recalculate_place_rating(db, place)

    db.commit()
    db.refresh(review)
    return review


def delete_review(
    db: Session, place_id: int, review_id: int, password: str
) -> bool:
    """리뷰 삭제. 비밀번호 확인 후 삭제 + 평점 재계산.

    반환: 삭제 성공 True, 리뷰 없음 False (라우터에서 404).
    """
    review = db.get(Review, review_id)
    if review is None or review.place_id != place_id:
        return False
    if not verify_password(password, review.password):
        raise PasswordMismatch

    db.delete(review)

    # 리뷰가 빠졌으므로 가중 평균 캐시 재계산 (flush로 삭제 반영 후 집계)
    place = db.get(Place, place_id)
    _recalculate_place_rating(db, place)

    db.commit()
    return True


# 크롤링 원본 평점에 부여하는 가중치(가상 인원수).
# 원본 평점을 "BASE_WEIGHT명이 준 평점"처럼 취급한다.
# 우리 리뷰가 BASE_WEIGHT개 쌓이면 원본과 우리 리뷰가 반반씩 반영된다.
BASE_WEIGHT = 10


def _recalculate_place_rating(db: Session, place: Place) -> None:
    """빵집의 rating(최종 별점)·review_count(우리 리뷰 개수) 재계산.

    - 원본 평점(base_rating) 있음: 가중 평균
        rating = (base_rating × W + 우리리뷰합) / (W + 우리리뷰수)
    - 원본 평점 없음(base_rating == 0): 우리 리뷰 순수 평균

    방금 add한 리뷰는 아직 commit 전이지만 flush하면 쿼리에 잡힘.
    """
    db.flush()  # 미확정 리뷰를 DB 세션에 반영해 집계에 포함

    reviews = db.scalars(
        select(Review).where(Review.place_id == place.id)
    ).all()

    count = len(reviews)
    place.review_count = count
    our_sum = sum(r.rating for r in reviews)

    if place.base_rating > 0:
        # 원본 평점을 가상 리뷰 W개로 취급해 가중 평균
        weighted = (place.base_rating * BASE_WEIGHT + our_sum) / (BASE_WEIGHT + count)
        place.rating = round(weighted, 1)
    elif count:
        # 원본 없음 → 우리 리뷰 순수 평균
        place.rating = round(our_sum / count, 1)
    else:
        place.rating = 0.0