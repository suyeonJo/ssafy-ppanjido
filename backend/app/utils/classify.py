# app/utils/classify.py
"""빵집 유형(types) 분류 + 마커 아이콘(marker_icon) 부여.

seed_places.py 적재 시점에 호출해서 값을 채움.
분류 기준을 바꾸면 이 파일만 수정하고 seed를 재실행하면 됨.
"""

import random

# 마커 이모지 후보 (랜덤 부여)
MARKER_ICONS = ["🥐", "🍞", "🥖", "🥨"]

# 유형별 메뉴 키워드 (메뉴명에 포함되면 해당 유형으로 판정)
TYPE_KEYWORDS: dict[str, list[str]] = {
    "케이크": [
        "케이크", "케익", "케잌", "티라미수", "무스", "쇼트케이크",
        "치즈케이크", "롤케이크", "생크림",
    ],
    "떡": [
        "떡", "찰떡", "인절미", "주악", "약과", "한과", "송편",
        "경단", "절편", "가래떡", "모찌",
    ],
    "빵": [
        "빵", "바게트", "바게뜨", "크루아상", "크로와상", "베이글",
        "도넛", "도너츠", "소보로", "식빵", "치아바타", "깜빠뉴",
        "브리오슈", "프레첼", "번", "토스트", "샌드위치", "파니니",
        "마들렌", "휘낭시에", "까눌레", "스콘", "쿠키", "타르트",
        "파이", "마카롱", "머핀", "브라우니", "러스크",
    ],
}

DEFAULT_TYPE = "빵"       # 아무 키워드도 안 잡힐 때
COMBINED_TYPE = "종합"    # 2개 이상 유형이면 추가


def pick_marker_icon() -> str:
    """🥐🍞🥖🥨 중 랜덤 1개."""
    return random.choice(MARKER_ICONS)


def classify_types(menu_names: list[str]) -> list[str]:
    """메뉴명 리스트를 보고 빵집 유형을 판정.

    - 케이크/떡/빵 키워드 매칭 -> 해당 유형 부여
    - 2개 이상 유형 -> "종합" 추가
    - 메뉴가 없거나 아무것도 안 잡히면 -> ["빵"] (기본값)

    예: ["소금빵", "생크림케이크"] -> ["빵", "케이크", "종합"]
    """
    if not menu_names:
        return [DEFAULT_TYPE]

    joined = " ".join(menu_names)
    matched = [
        t for t, keywords in TYPE_KEYWORDS.items()
        if any(kw in joined for kw in keywords)
    ]

    if not matched:
        return [DEFAULT_TYPE]
    if len(matched) >= 2:
        matched.append(COMBINED_TYPE)
    return matched
