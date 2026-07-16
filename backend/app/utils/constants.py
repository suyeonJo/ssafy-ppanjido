# app/utils/constants.py
"""지도/검색 관련 상수."""

# 성심당 본점 (대전 중구 대종로480번길 15) - "전체" 필터의 기본 중심점
SUNGSIMDANG_NAME = "성심당본점"
SUNGSIMDANG_LAT = 36.3276812
SUNGSIMDANG_LNG = 127.4273136

# 프론트 지도 줌 힌트 (숫자가 클수록 확대)
ZOOM_SEARCH_NAME = 16   # 빵집 이름 검색: 특정 가게에 밀착
ZOOM_SEARCH_MENU = 15   # 메뉴 검색: 랜덤 선정 가게 중심
ZOOM_DISTRICT = 20      # 구 필터: 구 전체가 보이게 줌아웃
ZOOM_ALL = 12           # 전체: 시 단위 줌아웃

# 검색 결과 최대 개수 (연관도 상위 N개)
SEARCH_LIMIT = 10
