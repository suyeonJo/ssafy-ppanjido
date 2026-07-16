# app/services/chat.py
from openai import OpenAI
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.place import Place
from app.services.place_service import search_places_for_chat
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
)
from app.schemas.place import PlaceOut


DISTRICTS = [
    "동구",
    "중구",
    "서구",
    "유성구",
    "대덕구",
]

# TODO: SELECT DISTINCT name FROM menus 에서 자주 등장하는
#       토큰을 뽑아 실데이터 기반으로 채울 것.
BREAD_KEYWORDS = [
    "케이크",
    "소금빵",
    "크루아상",
    "베이글",
    "휘낭시에",
    "마들렌",
    "스콘",
    "타르트",
    "도넛",
    "식빵",
    "바게트",
    "까눌레",
    "몽블랑",
    "마카롱",
    "쿠키",
    "파이",
    "튀김소보로",
]

# 표기 변형 -> 표준 키워드
KEYWORD_ALIASES = {
    "카눌레": "까눌레",
    "크로와상": "크루아상",
    "휘낭시": "휘낭시에",
    "베이컨빵": "베이컨",
}


SYSTEM_INSTRUCTIONS = """
너는 대전 빵집 추천 서비스 '꿈돌이 빵지도'의 챗봇이다.

역할:
- 사용자가 원하는 대전 지역과 빵 종류를 파악한다.
- 대전 빵집 탐색과 추천을 돕는다.
- 친절하고 간결한 한국어로 답한다.

규칙:
- 빵집 추천은 반드시 [검색된 빵집 데이터]에 있는 매장만 사용한다.
- 데이터에 있는 평점, 리뷰 수, 대표 메뉴는 그대로 인용해도 된다.
- 데이터에 없는 매장, 영업시간, 가격은 언급하지 않는다.
- 검색 결과가 "(검색된 빵집 없음)"이면 지역이나 빵 종류를
  바꿔보라고 안내하고, 임의의 매장을 추천하지 않는다.
- 사용자가 구역을 말하지 않았다면 대전 전체 기준으로 안내한다.
- 질문에 구역이 명시되어 있으면 전달된 필터보다 질문의 구역을 우선한다.
- 지역과 빵 종류가 모두 없으면 추천하기 전에 먼저 되묻는다.

답변 형식:
- 한두 문장의 짧은 도입으로 시작한다.
- 추천 매장은 최대 3곳까지만 아래 형식으로 나열한다.
- 매장마다 대표 메뉴는 2~3개만 골라 적는다.
- 나열 후 한 문장으로 마무리하거나 추가 조건을 제안한다.
- 이모지는 형식에 지정된 것 외에는 사용하지 않는다.

추천 답변 예시:
유성구에서 소금빵이 유명한 곳 세 군데를 골라봤어요!

🥐 **몽심** · 유성구
⭐ 4.7 · 리뷰 1,824개
대표메뉴: 소금빵, 앙버터

🥐 **하레하레 어은점** · 유성구
⭐ 4.5 · 리뷰 932개
대표메뉴: 명란바게트, 소금빵

🥐 **베이커리37** · 유성구
⭐ 4.4 · 리뷰 517개
대표메뉴: 소금빵, 휘낭시에

궁금한 곳 있으면 더 자세히 알려드릴게요. 다른 구도 볼까요?
""".strip()


def extract_district(
    message: str,
) -> str | None:
    for district in DISTRICTS:
        if district in message:
            return district

    return None


def extract_bread_keyword(
    message: str,
) -> str | None:
    for alias, canonical in KEYWORD_ALIASES.items():
        if alias in message:
            return canonical

    for keyword in BREAD_KEYWORDS:
        if keyword in message:
            return keyword

    return None


def create_openai_client() -> OpenAI:
    settings = get_settings()

    return OpenAI(
        api_key=settings.OPENAI_API_KEY,
    )


def format_place_context(
    places: list[Place],
) -> str:
    if not places:
        return "(검색된 빵집 없음)"

    lines = []

    for place in places:
        menus = ", ".join(
            menu.name for menu in place.menus[:5]
        )

        lines.append(
            f"- {place.name}"
            f" | {place.district} {place.address or ''}"
            f" | 평점 {place.rating}"
            f" (리뷰 {place.review_count}개)"
            f" | 대표메뉴: {menus or '정보 없음'}"
        )

    return "\n".join(lines)


def build_model_input(
    request: ChatRequest,
    district: str | None,
    keyword: str | None,
    place_context: str,
) -> list[dict[str, str]]:
    input_messages: list[dict[str, str]] = []

    for history_message in request.history[-6:]:
        input_messages.append(
            {
                "role": history_message.role,
                "content": history_message.content,
            }
        )

    current_message = f"""
현재 사용자 조건:
- 지역: {district or "대전 전체"}
- 빵 종류: {keyword or "지정되지 않음"}

[검색된 빵집 데이터]
{place_context}

사용자 질문:
{request.message}
""".strip()

    input_messages.append(
        {
            "role": "user",
            "content": current_message,
        }
    )

    return input_messages


def create_chat_response(
    request: ChatRequest,
    db: Session,
) -> ChatResponse:
    settings = get_settings()
    client = create_openai_client()

    district = (
        extract_district(request.message)
        or request.district
    )

    keyword = (
        extract_bread_keyword(request.message)
        or request.bakery_type
    )

    # 조건이 하나도 없으면 DB 검색을 건너뛴다.
    # (인사말 등에 불필요한 컨텍스트 주입 방지,
    #  시스템 프롬프트의 "먼저 되묻는다" 규칙과 일치)
    if district or keyword:
        places = search_places_for_chat(
            db=db,
            district=district,
            keyword=keyword,
        )
    else:
        places = []

    place_context = format_place_context(places)

    model_input = build_model_input(
        request=request,
        district=district,
        keyword=keyword,
        place_context=place_context,
    )

    response = client.responses.create(
        model=settings.OPENAI_MODEL,
        instructions=SYSTEM_INSTRUCTIONS,
        input=model_input,
    )

    answer = response.output_text.strip()

    if not answer:
        answer = (
            "답변을 생성하지 못했어요. "
            "질문을 조금 다르게 입력해주세요."
        )

    return ChatResponse(
        answer=answer,
        district=district,
        bakery_type=keyword,
        places=[
            PlaceOut.model_validate(place)
            for place in places
        ],
    )