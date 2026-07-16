# scripts/seed.py
"""DB 기본 상태 구성: python -m scripts.seed"""
"""충돌시에만 사용"""
from app.core.database import Base, SessionLocal, engine
from scripts.seed_places import seed_places
from scripts.seed_dummy import seed_dummy


def run_all(db=None) -> None:
    Base.metadata.create_all(bind=engine)
    own_session = db is None
    db = db or SessionLocal()
    try:
        n_places, n_menus = seed_places(db)   # 1) CSV -> Place (먼저!)
        seed_dummy(db)                        # 2) 더미 (Place 참조 가능)
        db.commit()
        print(f"완료: places {n_places}, menus {n_menus}, 더미 데이터 적재")
    except Exception:
        db.rollback()
        raise
    finally:
        if own_session:
            db.close()


if __name__ == "__main__":
    run_all()