from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.chat import router as chat_router
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine

# create_all 전에 모델 import 필요
from app.models import place, post, review  # noqa: F401
from app.models.place import Place  # 데이터 존재 확인용

from app.routers import place as place_router
from app.routers import post as post_router
from app.routers import review as review_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1) 테이블 보장 (없으면 생성, 있으면 넘어감)
    Base.metadata.create_all(bind=engine)

    # 2) DB가 비어있을 때만 seed 자동 적재
    db = SessionLocal()
    try:
        if db.query(Place).count() == 0:
            from scripts.seed import run_all

            run_all(db)
            print("빈 DB 감지 → seed 자동 적재 완료")
        else:
            print("기존 데이터 유지 → seed 건너뜀")
    finally:
        db.close()

    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="대전 빵집 지도 및 챗봇 API",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    place_router.router,
    prefix=settings.API_PREFIX,
)

app.include_router(
    review_router.router,
    prefix=settings.API_PREFIX,
)

app.include_router(
    post_router.router,
    prefix=settings.API_PREFIX,
)

app.include_router(
    chat_router,
)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "message": f"{settings.APP_NAME} 실행 중",
    }


@app.get("/health")
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
    }