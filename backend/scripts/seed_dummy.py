# scripts/seed_dummy.py
"""더미 게시글/댓글/리뷰 적재.

- 추가 전용: 기존 데이터를 지우지 않음 (places는 아예 안 건드림)
- 중복 방지: 게시글이 이미 있으면 건너뜀
- 단독 실행: python -m scripts.seed_dummy
"""

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.place import Place
from app.models.post import Comment, Post
from app.models.review import Review

DEFAULT_PASSWORD = "1234"  # 더미 공통 비밀번호 (수정/삭제 테스트용)


def _dt(s: str) -> datetime:
    """'2026.07.12' 또는 '2026.07.12 14:20' -> datetime"""
    fmt = "%Y.%m.%d %H:%M" if " " in s else "%Y.%m.%d"
    return datetime.strptime(s, fmt)


# ==============================
# 더미 데이터 (App.vue에서 이관)
# ==============================
DUMMY_POSTS = [
    {
        "title": "대전 빵지순례 코스 추천해주세요!",
        "category": "빵지순례",
        "author_name": "빵덕후",
        "date": "2026.07.12",
        "views": 123,
        "likes": 18,
        "thumbnail": "🥐",
        "content": "대전에서 빵지순례를 해보려고 하는데 어떤 순서로 방문하면 좋을까요?\n\n성심당 본점에서 시작해서 이동하기 편한 코스를 추천받고 싶어요. 중간에 함께 들르기 좋은 카페나 숨은 빵집도 알려주세요.",
    },
    {
        "title": "성심당 말고 숨은 빵집 추천",
        "category": "맛집추천",
        "author_name": "대전러버",
        "date": "2026.07.11",
        "views": 98,
        "likes": 8,
        "thumbnail": "🥖",
        "content": "성심당 외에도 대전에서 꼭 가볼 만한 숨은 빵집이 있다면 추천해주세요.\n\n소금빵이나 크루아상을 좋아하고, 너무 붐비지 않는 곳이면 더 좋아요.",
    },
    {
        "title": "빵 보관 꿀팁 공유합니다",
        "category": "자유게시판",
        "author_name": "꿈돌이왕",
        "date": "2026.07.10",
        "views": 76,
        "likes": 20,
        "thumbnail": "🍞",
        "content": "빵을 오래 맛있게 보관할 수 있는 방법을 공유합니다.\n\n당일 먹을 빵은 밀폐 용기에 보관하고, 오래 보관할 빵은 한 번 먹을 분량으로 나누어 냉동하는 게 좋아요.",
    },
    {
        "title": "대전 빵 축제 다녀왔어요!",
        "category": "자유게시판",
        "author_name": "빵축제러",
        "date": "2026.07.09",
        "views": 54,
        "likes": 30,
        "thumbnail": "🥐",
        "content": "대전 빵 축제에 다녀왔어요!\n\n생각보다 다양한 빵집이 참여했고 시식 행사도 많아서 재미있었습니다. 다음에도 다시 가고 싶어요.",
    },
    {
        "title": "유성구 소금빵 맛집이 궁금해요",
        "category": "질문/답변",
        "author_name": "소금빵러버",
        "date": "2026.07.08",
        "views": 65,
        "likes": 9,
        "thumbnail": "🥨",
        "content": "유성구에서 소금빵이 맛있는 곳을 찾고 있어요.\n\n겉은 바삭하고 속은 촉촉한 스타일을 좋아합니다.",
    },
    {
        "title": "은행동 디저트 카페 추천",
        "category": "맛집추천",
        "author_name": "대전산책러",
        "date": "2026.07.07",
        "views": 112,
        "likes": 81,
        "thumbnail": "🍰",
        "content": "은행동에서 빵과 디저트를 함께 즐길 수 있는 카페를 추천해주세요.\n\n친구와 조용히 이야기하기 좋은 곳이면 좋겠습니다.",
    },
    {
        "title": "대전역에서 시작하는 빵지순례",
        "category": "빵지순례",
        "author_name": "빵길잡이",
        "date": "2026.07.06",
        "views": 83,
        "likes": 1,
        "thumbnail": "🥐",
        "content": "대전역에서 출발해 걸어서 다닐 수 있는 빵지순례 코스를 정리해봤어요.\n\n대전역 주변부터 은행동까지 이동하면 여러 빵집을 한 번에 방문할 수 있습니다.",
    },
    {
        "title": "케이크 예약하기 좋은 빵집 알려주세요",
        "category": "질문/답변",
        "author_name": "케이크좋아",
        "date": "2026.07.05",
        "views": 71,
        "likes": 23,
        "thumbnail": "🎂",
        "content": "생일 케이크를 예약하려고 해요.\n\n디자인이 예쁘고 너무 달지 않은 케이크를 판매하는 곳을 추천해주세요.",
    },
    {
        "title": "주말에 다녀온 유성구 빵집 후기",
        "category": "자유게시판",
        "author_name": "주말빵순이",
        "date": "2026.07.04",
        "views": 104,
        "likes": 75,
        "thumbnail": "🍞",
        "content": "주말에 유성구에 있는 작은 빵집을 다녀왔어요.\n\n매장은 작았지만 빵 종류가 다양하고 직원분들도 친절했습니다.",
    },
    {
        "title": "대덕구에 새로 생긴 베이커리",
        "category": "맛집추천",
        "author_name": "대덕구주민",
        "date": "2026.07.03",
        "views": 48,
        "likes": 10,
        "thumbnail": "🥖",
        "content": "대덕구에 새로 생긴 베이커리를 소개합니다.\n\n식사빵 종류가 많고 아침 일찍 방문하면 갓 구운 빵을 구매할 수 있어요.",
    },
]

# post_index: DUMMY_POSTS 리스트에서의 순서 (0부터). id는 DB가 부여하므로 인덱스로 연결.
DUMMY_COMMENTS = [
    {
        "post_index": 0,
        "author_name": "빵순이",
        "content": "성심당 본점에서 시작해서 중앙로 쪽으로 이동하는 코스 추천해요!",
        "date": "2026.07.12 14:20",
    },
    {
        "post_index": 0,
        "author_name": "대전토박이",
        "content": "은행동 쪽 숨은 빵집도 같이 들르면 좋아요.",
        "date": "2026.07.12 15:03",
    },
    {
        "post_index": 1,
        "author_name": "소금빵러버",
        "content": "유성구 쪽에도 괜찮은 곳이 많아요!",
        "date": "2026.07.11 18:15",
    },
]

# place_name: 상호명 부분 매칭으로 연결. DB에 없으면 첫 번째 가게로 폴백.
DUMMY_REVIEWS = [
    {
        "place_name": "성심당",
        "author_name": "빵순이",
        "rating": 5,
        "date": "2026.07.12",
        "content": "튀김소보로가 정말 바삭하고 맛있었어요!",
    },
    {
        "place_name": "성심당",
        "author_name": "꿈돌이왕이",
        "rating": 4,
        "date": "2026.07.10",
        "content": "종류도 다양하고 매장도 넓어서 좋아요.",
    },
]


def seed_dummy(db: Session) -> None:
    """더미 게시글/댓글/리뷰 적재. 세션 관리(commit 등)는 호출자 책임."""
    # 중복 방지: 이미 게시글이 있으면 건너뜀 (추가 전용이라 두 번 돌리면 두 벌 생기므로)
    if db.query(Post).count() > 0:
        print("게시글이 이미 있어 더미 적재를 건너뜀")
        return

    pw = DEFAULT_PASSWORD  

    # 1) 게시글
    posts: list[Post] = []
    for d in DUMMY_POSTS:
        post = Post(
            author_name=d["author_name"],
            password=pw,
            title=d["title"],
            category=d["category"],
            content=d["content"],
            thumbnail=d["thumbnail"],
            views=d["views"],
            likes=d["likes"],
            created_at=_dt(d["date"]),
        )
        db.add(post)
        posts.append(post)

    db.flush()  # DB가 부여한 post.id 확보 (commit 아님)

    # 2) 댓글 (post_index -> 실제 id 연결) + comments_count 갱신
    for c in DUMMY_COMMENTS:
        target = posts[c["post_index"]]
        db.add(
            Comment(
                post_id=target.id,
                author_name=c["author_name"],
                password=pw,
                content=c["content"],
                created_at=_dt(c["date"]),
            )
        )
        target.comments_count += 1

    # 3) 리뷰 (가게 이름으로 연결) + place 평점 캐시 재계산
    from app.services.review import _recalculate_place_rating

    touched_places = set()
    for r in DUMMY_REVIEWS:
        place = (
            db.query(Place)
            .filter(Place.name.contains(r["place_name"]))
            .order_by(Place.name)
            .first()
        ) or db.query(Place).first()

        if place is None:
            print(f"  [경고] 연결할 가게 없음 -> 리뷰 스킵: {r['content'][:20]}")
            continue

        db.add(
            Review(
                place_id=place.id,
                author_name=r["author_name"],
                password=pw,
                rating=r["rating"],
                content=r["content"],
                created_at=_dt(r["date"]),
            )
        )
        touched_places.add(place)

    # 리뷰 개수 + 가중평균(base_rating 반영)을 한 번에 갱신
    for place in touched_places:
        _recalculate_place_rating(db, place)

    print(
        f"더미 적재 준비: 게시글 {len(DUMMY_POSTS)}건, "
        f"댓글 {len(DUMMY_COMMENTS)}건, 리뷰 {len(DUMMY_REVIEWS)}건"
    )


if __name__ == "__main__":
    from app.core.database import Base, SessionLocal, engine

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_dummy(db)
        db.commit()
        print("더미 데이터 적재 완료")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()