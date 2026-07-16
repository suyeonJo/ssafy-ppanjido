import logging

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from openai import (
    APIConnectionError,
    APIError,
    AuthenticationError,
    RateLimitError,
)

from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
)
from app.services.chat_service import (
    create_chat_response,
)

from app.core.database import get_db


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api",
    tags=["chat"],
)


@router.post(
    "/chat",
    response_model=ChatResponse,
)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
) -> ChatResponse:
    try:
        return create_chat_response(
            request=request,
            db=db,
        )   

    except AuthenticationError as error:
        logger.exception(
            "OpenAI API 인증 실패",
        )

        raise HTTPException(
            status_code=500,
            detail="챗봇 API 인증 설정을 확인해주세요.",
        ) from error

    except RateLimitError as error:
        logger.exception(
            "OpenAI API 사용량 제한",
        )

        raise HTTPException(
            status_code=429,
            detail=(
                "챗봇 요청이 많아요. "
                "잠시 후 다시 시도해주세요."
            ),
        ) from error

    except APIConnectionError as error:
        logger.exception(
            "OpenAI API 연결 실패",
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "AI 서버에 연결할 수 없어요."
            ),
        ) from error

    except APIError as error:
        logger.exception(
            "OpenAI API 오류",
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "AI 답변을 생성하는 중 "
                "문제가 발생했어요."
            ),
        ) from error

    except Exception as error:
        logger.exception(
            "처리되지 않은 챗봇 오류",
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "챗봇 처리 중 오류가 발생했어요."
            ),
        ) from error