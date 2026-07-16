from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

# SQLite는 기본적으로 커넥션을 만든 스레드에서만 쓰도록 막아둠.
# FastAPI는 요청을 여러 스레드에서 처리할 수 있으므로 이 제약을 풀어줘야 함.
# (Postgres로 바꾸면 이 connect_args는 필요 없음)
connect_args = (
    {"check_same_thread": False}
    if settings.DATABASE_URL.startswith("sqlite")
    else {}
)

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=settings.DEBUG,  # DEBUG=true면 실행되는 SQL을 콘솔에 찍어줌
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    """모든 SQLAlchemy 모델이 상속할 베이스 클래스.

    models/ 아래 chat, place, post, review 모델이 전부 이걸 상속함.
    """
    pass


def get_db() -> Generator[Session, None, None]:
    """FastAPI 의존성. 요청마다 세션을 열고, 끝나면 확실히 닫음.

    라우터에서 이렇게 씀:
        @router.get("/places")
        def list_places(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()