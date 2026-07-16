# scripts/inspect_db.py
"""기존 DB 데이터 현황 파악용 스크립트.

실행: python -m scripts.inspect_db
"""
from collections import Counter

from sqlalchemy import func, select

from app.core.database import SessionLocal  # 프로젝트 세션 팩토리 경로에 맞게 수정
from app.models.place import Menu, Place


def main() -> None:
    db = SessionLocal()

    try:
        # 1. 전체 규모
        total_places = db.scalar(
            select(func.count(Place.id))
        )
        total_menus = db.scalar(
            select(func.count(Menu.id))
        )
        print(f"총 빵집 수: {total_places}")
        print(f"총 메뉴 수: {total_menus}")
        print()

        # 2. 구별 분포
        print("=== 구별 빵집 수 ===")
        rows = db.execute(
            select(
                Place.district,
                func.count(Place.id),
            )
            .group_by(Place.district)
            .order_by(func.count(Place.id).desc())
        ).all()
        for district, count in rows:
            print(f"  {district}: {count}곳")
        print()

        # 3. 평점 분포 (검색 정렬 품질 체크)
        print("=== 평점 분포 ===")
        rows = db.execute(
            select(
                func.min(Place.rating),
                func.max(Place.rating),
                func.avg(Place.rating),
                func.count(Place.id).filter(Place.rating == 0),
            )
        ).one()
        print(f"  min={rows[0]}, max={rows[1]}, avg={rows[2]:.2f}")
        print(f"  평점 0 (미수집): {rows[3]}곳")
        print()

        # 4. 메뉴 없는 빵집 (프롬프트에 '정보 없음'으로 나갈 곳)
        no_menu_count = db.scalar(
            select(func.count(Place.id)).where(
                ~Place.menus.any()
            )
        )
        print(f"메뉴 정보 없는 빵집: {no_menu_count}곳")
        print()

        # 5. 메뉴명 토큰 빈도 -> BREAD_KEYWORDS 후보
        print("=== 메뉴명 토큰 빈도 상위 30 ===")
        menu_names = db.scalars(select(Menu.name)).all()
        counter: Counter[str] = Counter()
        for name in menu_names:
            for token in name.split():
                if len(token) >= 2:
                    counter[token] += 1
        for token, count in counter.most_common(30):
            print(f"  {token}: {count}")
        print()

        # 6. 평점순 상위 10곳 샘플 (챗봇이 자주 인용할 데이터)
        print("=== 평점순 상위 10곳 ===")
        places = db.scalars(
            select(Place)
            .order_by(
                Place.rating.desc(),
                Place.review_count.desc(),
            )
            .limit(10)
        ).all()
        for p in places:
            menus = ", ".join(m.name for m in p.menus[:3])
            print(
                f"  {p.name} | {p.district}"
                f" | 평점 {p.rating} (리뷰 {p.review_count})"
                f" | {menus or '메뉴 없음'}"
            )

    finally:
        db.close()


if __name__ == "__main__":
    main()