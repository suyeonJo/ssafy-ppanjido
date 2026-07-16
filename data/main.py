# -*- coding: utf-8 -*-
"""
네이버 지도 크롤러 (v5 최종)
- 파리바게뜨/뚜레쥬르 포함 상호명은 수집 대상에서 제외 (결과 CSV에도 미포함)
- 메뉴: 메뉴명 클래스(lPzHi 등) 직접 수집, 대표/일반 구분 없이 최대 10개
- 실패 건은 별점 -1 -> 재실행 시 자동 재시도
- 종료/중단 시 항상: 수집 완료 개수 + 다음 수집 인덱스 출력
- 실행:
    python naver_map_crawler.py                      # 단일
    python naver_map_crawler.py --part 1 --total 2   # 분할
    python naver_map_crawler.py --merge --total 2    # 병합
"""

import re
import time
import random
import argparse
import urllib.parse

import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    StaleElementReferenceException,
)
from webdriver_manager.chrome import ChromeDriverManager

# ==============================
# 설정
# ==============================
INPUT_CSV = "data_original.csv"
OUTPUT_CSV = "data_result.csv"
ENCODING = "utf-8-sig"
HEADLESS = False
WAIT_SEC = 10
MENU_LIMIT = 10

# 수집 제외 프랜차이즈 (표기 변형 포함: 파리바게뜨/파리바게트, 뚜레쥬르/뚜레주르)
SKIP_PATTERN = re.compile(r"파리\s*바게[뜨트]|뚜레[쥬주]르")

# 메뉴명이 직접 박혀 있는 요소 (실제 HTML 확인 기반)
NAME_SELECTORS = [
    "div[data-nclicks-area-code='bmv'] span.lPzHi",  # 일반 메뉴 탭 (확인됨)
    "span.lPzHi",
    "[class*='MenuContent__tit']",
    # "[class*='OrderHome__name']",
]


def part_csv(part, total):
    if total == 1:
        return OUTPUT_CSV
    return f"data_result_part{part}.csv"


def make_driver():
    options = Options()
    if HEADLESS:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1400,900")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    )
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()), options=options
    )
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"},
    )
    return driver


def human_sleep(a=1.2, b=2.5):
    time.sleep(random.uniform(a, b))


def switch_to_iframe(driver, iframe_id, timeout=WAIT_SEC):
    driver.switch_to.default_content()
    try:
        WebDriverWait(driver, timeout).until(
            EC.frame_to_be_available_and_switch_to_it((By.ID, iframe_id))
        )
        return True
    except TimeoutException:
        return False


def open_detail(driver, query):
    url = "https://map.naver.com/p/search/" + urllib.parse.quote(query)
    driver.get(url)
    human_sleep(2.0, 3.5)

    if switch_to_iframe(driver, "entryIframe", timeout=4):
        return True

    if not switch_to_iframe(driver, "searchIframe", timeout=5):
        return False
    try:
        first = WebDriverWait(driver, WAIT_SEC).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "ul > li a[href*='place'], ul > li div a")
            )
        )
        driver.execute_script("arguments[0].click();", first)
    except TimeoutException:
        return False

    human_sleep(1.5, 2.5)
    return switch_to_iframe(driver, "entryIframe", timeout=WAIT_SEC)


def get_rating(driver):
    xpaths = [
        "//span[contains(@class,'PXMot') and contains(.,'별점')]",
        "//span[contains(.,'별점')]/following-sibling::em",
        "//span[contains(.,'별점')]",
    ]
    for xp in xpaths:
        try:
            el = driver.find_element(By.XPATH, xp)
            text = el.text.replace("별점", "").strip()
            num = "".join(ch for ch in text if ch.isdigit() or ch == ".")
            if num:
                return float(num)
        except (NoSuchElementException, ValueError):
            continue
    return 0


def click_menu_tab(driver):
    """'메뉴' 탭 클릭. 이미 선택돼 있으면 클릭 생략."""
    candidates = [
        (By.CSS_SELECTOR, "a[role='tab'][href*='/menu']"),   # href 경로 기반 (가장 견고)
        (By.CSS_SELECTOR, "a._tab-menu"),                     # 확인된 탭 클래스
        (By.XPATH, "//a[@role='tab'][.//span[normalize-space()='메뉴']]"),  # 텍스트 기반
    ]
    for by, sel in candidates:
        try:
            tab = driver.find_element(by, sel)
        except NoSuchElementException:
            continue
        try:
            if tab.get_attribute("aria-selected") == "true":
                return True  # 이미 메뉴 탭
            driver.execute_script("arguments[0].click();", tab)
            human_sleep(1.5, 2.5)
            return True
        except StaleElementReferenceException:
            continue
    return False


def _collect_names_here(driver):
    """현재 프레임에서 NAME_SELECTORS 우선순위대로 메뉴명 수집 시도."""
    for sel in NAME_SELECTORS:
        if not driver.find_elements(By.CSS_SELECTOR, sel):
            continue  # 이 프레임에 없는 셀렉터는 즉시 스킵

        # 레이지 로딩 유도: 마지막 요소 노출시키며 개수 안정될 때까지
        prev, stable = -1, 0
        for _ in range(6):
            els = driver.find_elements(By.CSS_SELECTOR, sel)
            if els:
                try:
                    driver.execute_script(
                        "arguments[0].scrollIntoView({block:'end'});", els[-1]
                    )
                except Exception:
                    pass
            count = len(els)
            if count == prev:
                stable += 1
                if stable >= 2 and count > 0:
                    break
            else:
                stable = 0
            prev = count
            time.sleep(0.8)

        # textContent 일괄 추출 (화면 밖/미렌더 요소도 안전)
        names = driver.execute_script(
            "return Array.from(document.querySelectorAll(arguments[0]))"
            ".map(e => (e.textContent || '').trim()).filter(Boolean);",
            sel,
        )
        menus = []
        for n in names:
            if len(menus) >= MENU_LIMIT:
                break
            n = n.split("\n")[0].strip()
            if n and n not in menus:
                menus.append(n)
        if menus:
            return menus
    return []


def get_menus(driver):
    """메뉴 탭 진입 후 메뉴명 수집.
    1) 현재 프레임(entryIframe)에서 요소 등장 대기 -> 수집
    2) 실패 시 중첩 iframe(스마트주문 등)을 순회하며 동일하게 시도
    """
    combined = ", ".join(NAME_SELECTORS)

    # 1) 현재 프레임에서 대기 후 수집
    try:
        WebDriverWait(driver, 6).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, combined))
        )
    except TimeoutException:
        pass
    menus = _collect_names_here(driver)
    if menus:
        return ", ".join(menus)

    # 2) 중첩 iframe 순회 (스마트주문 컨텐츠는 별도 iframe에 뜨는 경우가 있음)
    n_frames = len(driver.find_elements(By.TAG_NAME, "iframe"))
    for i in range(n_frames):
        frames = driver.find_elements(By.TAG_NAME, "iframe")
        if i >= len(frames):
            break
        try:
            driver.switch_to.frame(frames[i])
        except Exception:
            continue
        try:
            WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, combined))
            )
        except TimeoutException:
            pass
        menus = _collect_names_here(driver)
        try:
            driver.switch_to.parent_frame()
        except Exception:
            pass
        if menus:
            return ", ".join(menus)

    return ""


def crawl_one(driver, query):
    try:
        if not open_detail(driver, query):
            return False, 0, ""
        rating = get_rating(driver)
        # 1) 메뉴 탭 진입 (탭 없는 가게는 홈 화면 그대로)
        click_menu_tab(driver)
        # 2) 메뉴명 클래스(lPzHi 등)가 로드된 뒤 문자열 수집
        menus = get_menus(driver)
        return True, rating, menus
    except Exception as e:
        print(f"  [오류] {query}: {e}")
        return False, 0, ""
    finally:
        driver.switch_to.default_content()


def save(df, path):
    out = df.copy()
    out["대표 메뉴"] = out["대표 메뉴"].fillna("")
    out.to_csv(path, index=False, encoding=ENCODING)


def need_crawl(val):
    """미수집(NaN) 또는 실패(-1)만 크롤링 대상."""
    if pd.isna(val):
        return True
    try:
        return float(val) == -1
    except (TypeError, ValueError):
        return True

def get_shard(part, total):
    out_path = part_csv(part, total)
    try:
        shard = pd.read_csv(out_path, encoding=ENCODING)
        print(f"[파트{part}] 기존 결과 발견 -> 이어서 수집: {out_path}")
        return shard, out_path
    except FileNotFoundError:
        pass

    df = pd.read_csv(INPUT_CSV, encoding=ENCODING)

    # ★ 프랜차이즈 제외: 상호명에 패턴 매칭되는 행은 아예 제거 (결과에 미포함)
    before = len(df)
    mask = df["상호명"].astype(str).str.contains(SKIP_PATTERN, na=False)
    df = df[~mask].reset_index(drop=True)
    print(f"프랜차이즈 제외: {before}건 -> {len(df)}건 ({int(mask.sum())}건 제거)")

    n = len(df)
    size = (n + total - 1) // total
    start, end = (part - 1) * size, min(part * size, n)
    shard = df.iloc[start:end].reset_index(drop=True)
    print(f"[파트{part}/{total}] 담당 범위: {start} ~ {end - 1} (총 {len(shard)}건)")
    return shard, out_path


def run_part(part, total):
    df, out_path = get_shard(part, total)

    if "별점" not in df.columns:
        df["별점"] = None
    if "대표 메뉴" not in df.columns:
        df["대표 메뉴"] = None

    driver = make_driver()
    try:
        for idx, row in df.iterrows():
            if not need_crawl(df.at[idx, "별점"]):
                continue

            name = str(row.get("상호명", "")).strip()
            gu = str(row.get("구", "")).strip()

            print(f"[파트{part}] [{idx + 1}/{len(df)}] {name}")

            ok, rating, menus = crawl_one(driver, f"{gu} {name}".strip())
            if not ok:
                ok, rating, menus = crawl_one(driver, name)
            if not ok:
                rating = -1

            df.at[idx, "별점"] = rating
            df.at[idx, "대표 메뉴"] = menus
            status = "실패(-1)" if rating == -1 else f"별점 {rating}"
            print(f"    {status} / 메뉴: {menus if menus else '없음'}")

            save(df, out_path)
            human_sleep(2.0, 4.0)

    except KeyboardInterrupt:
        print(f"\n[파트{part}] Ctrl+C 감지 -> 저장 후 종료")
    finally:
        save(df, out_path)
        try:
            driver.quit()
        except Exception:
            pass
        print(f"저장 위치: {out_path}")


def merge(total):
    parts = []
    for p in range(1, total + 1):
        try:
            parts.append(pd.read_csv(part_csv(p, total), encoding=ENCODING))
            print(f"파트{p} 로드: {len(parts[-1])}건")
        except FileNotFoundError:
            print(f"[경고] {part_csv(p, total)} 없음 -> 건너뜀")
    if not parts:
        print("병합할 파일이 없어.")
        return
    merged = pd.concat(parts, ignore_index=True)
    merged["별점"] = pd.to_numeric(merged["별점"], errors="coerce").fillna(0)
    merged.loc[merged["별점"] == -1, "별점"] = 0
    merged["대표 메뉴"] = merged["대표 메뉴"].fillna("")
    merged.to_csv(OUTPUT_CSV, index=False, encoding=ENCODING)
    print(f"\n병합 완료: {OUTPUT_CSV} (총 {len(merged)}건)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--part", type=int, default=1)
    parser.add_argument("--total", type=int, default=1)
    parser.add_argument("--merge", action="store_true")
    args = parser.parse_args()

    if args.merge:
        merge(args.total)
    else:
        run_part(args.part, args.total)
