import hashlib
import json
import logging
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup, Tag

# ---------------------------------------------------------------------------
# 로깅 및 기본 설정
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("ow_patch_crawler")

BASE_PATCH_URL = "https://overwatch.blizzard.com/ko-kr/news/patch-notes/"
ALLOWED_HOST = "overwatch.blizzard.com"

# 요청 간격(초) 및 타임아웃 - IP 차단 방지를 위해 보수적으로 설정
REQUEST_DELAY_SEC = 2.5
REQUEST_TIMEOUT_SEC = 15

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# 한국어 / 영문 주요 영웅 및 패치 핵심 키워드 사전 (필요 시 확장 가능)
HERO_ALIASES: dict[str, list[str]] = {
    "D.Va": ["d.va", "디바"],
    "둠피스트": ["둠피스트", "doomfist"],
    "라인하르트": ["라인하르트", "reinhardt"],
    "라마트라": ["라마트라", "ramattra"],
    "로드호그": ["로드호그", "roadhog"],
    "마우가": ["마우가", "mauga"],
    "시그마": ["시그마", "sigma"],
    "오리사": ["오리사", "orisa"],
    "윈스턴": ["윈스턴", "winston"],
    "레킹볼": ["레킹볼", "wrecking ball", "볼"],
    "자리야": ["자리야", "zarya"],
    "해저드": ["해저드", "hazard"],
    "겐지": ["겐지", "genji"],
    "고양이": ["고양이"],
    "리퍼": ["리퍼", "reaper"],
    "메이": ["메이", "mei"],
    "바스티온": ["바스티온", "bastion"],
    "벤처": ["벤처", "venture"],
    "솔저: 76": ["솔저: 76", "솔저 76", "soldier: 76", "soldier 76"],
    "소전": ["소전", "sojourn"],
    "솜브라": ["솜브라", "sombra"],
    "시메트라": ["시메트라", "symmetra"],
    "애쉬": ["애쉬", "ashe"],
    "에코": ["에코", "echo"],
    "위도우메이커": ["위도우메이커", "widowmaker"],
    "정크랫": ["정크랫", "junkrat"],
    "캐서디": ["캐서디", "cassidy", "맥크리"],
    "토르비욘": ["토르비욘", "torbjorn", "토르비온"],
    "트레이서": ["트레이서", "tracer"],
    "파라": ["파라", "pharah"],
    "한조": ["한조", "hanzo"],
    "프레야": ["프레야", "freja"],
    "벤데타": ["벤데타", "vendetta"],
    "라이프위버": ["라이프위버", "lifeweaver"],
    "루시우": ["루시우", "lucio", "루시우스"],
    "메르시": ["메르시", "mercy"],
    "모이라": ["모이라", "moira"],
    "바티스트": ["바티스트", "baptiste"],
    "브리기테": ["브리기테", "brigitte"],
    "아나": ["아나", "ana"],
    "일리아리": ["일리아리", "illari"],
    "젠야타": ["젠야타", "zenyatta"],
    "주노": ["주노", "juno"],
    "키리코": ["키리코", "kiriko"],
    "우양": ["우양", "wuyang"],
}

SYSTEM_KEYWORDS: list[str] = [
    "경쟁전",
    "스타디움",
    "전장",
    "모드",
    "버그 수정",
    "밸런스",
    "매치메이킹",
    "대전 상대 찾기",
    "접근성",
    "오디오",
    "UI",
    "배틀 패스",
    "핫픽스",
]


# ---------------------------------------------------------------------------
# 1. HTTP / 브라우저 HTML 수집 함수 (구조 변경 시 교체 용이)
# ---------------------------------------------------------------------------
def fetch_html_requests(url: str, session: requests.Session) -> str | None:
    """정적 HTTP GET 요청으로 HTML을 가져옵니다. 실패 시 None을 반환합니다."""
    try:
        resp = session.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT_SEC)
        if resp.status_code == 404:
            logger.info("404 Not Found -> 건너뜀: %s", url)
            return None
        resp.raise_for_status()
        resp.encoding = resp.apparent_encoding or "utf-8"
        return resp.text
    except requests.RequestException as exc:
        logger.warning("요청 실패 (%s): %s", url, exc)
        return None


def fetch_html_playwright(url: str) -> str | None:
    """
    동적 렌더링이 필요한 경우 사용할 수 있는 Playwright 수집 함수입니다.
    playwright 패키지가 설치되어 있을 때만 호출하세요.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        logger.error("playwright가 설치되어 있지 않습니다. `pip install playwright`를 실행하세요.")
        return None

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=HEADERS["User-Agent"],
                locale="ko-KR",
            )
            page = context.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=25000)
            page.wait_for_timeout(1500)
            html = page.content()
            browser.close()
            return html
    except Exception as exc:
        logger.warning("Playwright 수집 실패 (%s): %s", url, exc)
        return None


def get_page_html(
    url: str,
    session: requests.Session,
    use_playwright_fallback: bool = False,
) -> str | None:
    """기본은 requests로 가져오고, 필요 시 Playwright로 폴백합니다."""
    html = fetch_html_requests(url, session)
    if html and len(BeautifulSoup(html, "lxml").get_text(strip=True)) > 200:
        return html

    if use_playwright_fallback:
        logger.info("정적 본문이 짧아 Playwright 폴백 시도: %s", url)
        return fetch_html_playwright(url)

    return html


# ---------------------------------------------------------------------------
# 2. 아카이브 URL 탐색 및 생성 함수
# ---------------------------------------------------------------------------
def is_valid_patch_url(url: str) -> bool:
    """오버워치 공식 패치노트 도메인 및 경로인지 검증합니다."""
    parsed = urlparse(url)
    if parsed.netloc and parsed.netloc != ALLOWED_HOST:
        return False
    return "/news/patch-notes" in parsed.path


def generate_archive_urls(
    start_year: int = 2024,
    start_month: int = 1,
    end_year: int | None = None,
    end_month: int | None = None,
) -> list[str]:
    """
    월별 아카이브 URL(예: .../live/2026/08/) 목록을 생성합니다.
    end_year/end_month가 없으면 현재 날짜 기준으로 생성합니다.
    """
    now = datetime.now()
    target_end_year = end_year if end_year is not None else now.year
    target_end_month = end_month if end_month is not None else now.month

    urls: list[str] = []
    year, month = start_year, start_month
    while (year, month) <= (target_end_year, target_end_month):
        urls.append(f"{BASE_PATCH_URL}live/{year:04d}/{month:02d}/")
        if month == 12:
            year += 1
            month = 1
        else:
            month += 1
    return urls


def discover_archive_links_from_index(index_html: str, base_url: str) -> list[str]:
    """초기 패치노트 페이지에서 연결된 월별/세부 패치노트 링크를 추출합니다."""
    soup = BeautifulSoup(index_html, "lxml")
    found: list[str] = []
    seen: set[str] = set()

    for a_tag in soup.find_all("a", href=True):
        href = str(a_tag["href"]).strip()
        if not href or href.startswith("#") or href.startswith("javascript:"):
            continue
        full_url = urljoin(base_url, href)
        if is_valid_patch_url(full_url):
            normalized = full_url.split("#")[0].split("?")[0]
            if not normalized.endswith("/") and re.search(r"/live/\d{4}/\d{2}$", normalized):
                normalized += "/"
            if normalized not in seen:
                seen.add(normalized)
                found.append(normalized)

    return found


# ---------------------------------------------------------------------------
# 3. 날짜 / 영웅 / 키워드 자동 추출 함수
# ---------------------------------------------------------------------------
def extract_patch_date(text: str, fallback_url: str = "") -> str:
    """
    제목 또는 본문 텍스트에서 패치 날짜를 추출해 'YYYY-MM-DD' 형식으로 반환합니다.
    찾지 못하면 URL의 연/월을 보조로 활용하거나 빈 문자열("")을 반환합니다.
    """
    # 예: 2026년 8월 12일 또는 2026-08-12 또는 2026.08.12
    kr_match = re.search(r"(20\d{2})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일", text)
    if kr_match:
        y, m, d = int(kr_match.group(1)), int(kr_match.group(2)), int(kr_match.group(3))
        if 1 <= m <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{m:02d}-{d:02d}"

    iso_match = re.search(r"\b(20\d{2})[-./](\d{1,2})[-./](\d{1,2})\b", text)
    if iso_match:
        y, m, d = int(iso_match.group(1)), int(iso_match.group(2)), int(iso_match.group(3))
        if 1 <= m <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{m:02d}-{d:02d}"

    # 예: August 12, 2026
    en_months = {
        "january": 1, "february": 2, "march": 3, "april": 4,
        "may": 5, "june": 6, "july": 7, "august": 8,
        "september": 9, "october": 10, "november": 11, "december": 12,
    }
    en_match = re.search(
        r"\b(" + "|".join(en_months.keys()) + r")\s+(\d{1,2}),\s*(20\d{2})\b",
        text,
        flags=re.IGNORECASE,
    )
    if en_match:
        m = en_months[en_match.group(1).lower()]
        d = int(en_match.group(2))
        y = int(en_match.group(3))
        return f"{y:04d}-{m:02d}-{d:02d}"

    # URL에서 /live/2026/08/ 형태가 있으면 YYYY-MM 형태로 fallback
    url_match = re.search(r"/live/(20\d{2})/(\d{2})/?", fallback_url)
    if url_match:
        return f"{url_match.group(1)}-{url_match.group(2)}"

    return ""


def extract_heroes_and_keywords(title: str, content: str) -> list[str]:
    """
    제목과 본문에서 언급된 영웅 이름 및 핵심 키워드를 추출해 중복 없는 리스트로 반환합니다.
    """
    combined_lower = f"{title}\n{content}".lower()
    matched: list[str] = []

    for canonical_hero, aliases in HERO_ALIASES.items():
        for alias in aliases:
            alias_low = alias.lower()
            # 영문 짧은 단어는 단어 경계 매칭, 한글/복합어는 포함 여부 확인
            if re.fullmatch(r"[a-z0-9\s:.-]+", alias_low) and len(alias_low) <= 4:
                pattern = r"(?<![a-z0-9])" + re.escape(alias_low) + r"(?![a-z0-9])"
                if re.search(pattern, combined_lower):
                    matched.append(canonical_hero)
                    break
            else:
                if alias_low in combined_lower:
                    matched.append(canonical_hero)
                    break

    for kw in SYSTEM_KEYWORDS:
        if kw.lower() in combined_lower and kw not in matched:
            matched.append(kw)

    return matched


# ---------------------------------------------------------------------------
# 4. 패치노트 본문 파싱 및 날짜/항목 단위 분리 함수 (구조 변경 시 수정 포인트)
# ---------------------------------------------------------------------------
def clean_text(text: str) -> str:
    """불필요한 공백과 연속 빈 줄을 정리합니다."""
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    non_empty = [line for line in lines if line]
    return "\n".join(non_empty).strip()


def locate_main_container(soup: BeautifulSoup) -> Tag:
    """페이지 구조 변경 시 본문 컨테이너 선택자만 수정하면 되도록 분리했습니다."""
    for selector in [
        "main",
        "article",
        "[class*='PatchNotes']",
        "[class*='patch-notes']",
        "[class*='patchNotes']",
        "#main-content",
    ]:
        node = soup.select_one(selector)
        if node and len(node.get_text(strip=True)) > 150:
            return node
    return soup.body if soup.body else soup


def split_patch_sections(container: Tag, page_title: str) -> list[dict[str, str]]:
    """
    페이지 본문을 패치 날짜 블록 또는 주요 섹션(h2/h3 등) 단위로 분리합니다.
    RAG 검색 정확도를 위해 한 달 전체를 단일 덩어리로 묶지 않고 세분화합니다.
    """
    # 내비게이션/푸터/쿠키 배너 노이즈 제거
    for noise in container.select("nav, footer, script, style, noscript, iframe"):
        noise.decompose()

    headings = container.find_all(["h1", "h2", "h3", "h4"])
    sections: list[dict[str, str]] = []

    if headings:
        current_title = page_title
        current_lines: list[str] = []

        # 헤딩 등장 이전 도입 텍스트가 있다면 별도 섹션으로 보존
        first_heading = headings[0]
        intro_parts: list[str] = []
        for sibling in container.descendants:
            if sibling == first_heading:
                break
            if isinstance(sibling, Tag) and sibling.name in ["p", "li"]:
                txt = sibling.get_text(" ", strip=True)
                if txt and txt not in intro_parts:
                    intro_parts.append(txt)

        if intro_parts:
            sections.append(
                {
                    "section_title": page_title,
                    "text": clean_text("\n".join(intro_parts)),
                }
            )

        for idx, h in enumerate(headings):
            h_text = clean_text(h.get_text(" ", strip=True))
            if not h_text:
                continue

            # 다음 헤딩 전까지의 형제/하위 텍스트 수집
            body_lines: list[str] = []
            next_h = headings[idx + 1] if idx + 1 < len(headings) else None

            for el in h.find_all_next():
                if next_h is not None and el == next_h:
                    break
                if el.name in ["h1", "h2", "h3", "h4"]:
                    break
                if el.name in ["p", "li", "dt", "dd"]:
                    line = clean_text(el.get_text(" ", strip=True))
                    if line and (not body_lines or body_lines[-1] != line):
                        body_lines.append(line)

            merged_body = clean_text("\n".join(body_lines))
            if merged_body:
                # 제목과 섹션명을 조합해 문맥 유지
                combined_heading = (
                    h_text if page_title in h_text else f"{page_title} - {h_text}"
                )
                sections.append(
                    {
                        "section_title": combined_heading,
                        "text": merged_body,
                    }
                )

    # 헤딩 구조가 없는 경우 문단/날짜 기준으로 분할
    if not sections:
        raw_text = clean_text(container.get_text("\n", strip=True))
        if raw_text:
            date_blocks = re.split(
                r"(?=(?:20\d{2}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일|\b20\d{2}-\d{2}-\d{2}\b))",
                raw_text,
            )
            for block in date_blocks:
                blk = clean_text(block)
                if len(blk) >= 30:
                    first_line = blk.splitlines()[0][:120]
                    sections.append(
                        {
                            "section_title": first_line or page_title,
                            "text": blk,
                        }
                    )

    return sections


def make_doc_id(source_url: str, section_title: str, index: int) -> str:
    """URL, 섹션 제목, 순번을 바탕으로 결정적 고유 ID를 생성합니다."""
    raw_key = f"{source_url}|{section_title}|{index}"
    digest = hashlib.sha1(raw_key.encode("utf-8")).hexdigest()[:12]
    return f"ow_patch_{digest}"


def parse_patch_page(html: str, source_url: str) -> list[dict[str, Any]]:
    """단일 패치노트/아카이브 HTML을 파싱하여 RAG용 레코드 리스트로 변환합니다."""
    soup = BeautifulSoup(html, "lxml")

    title_el = soup.find(["h1", "title"])
    page_title = clean_text(title_el.get_text(" ", strip=True)) if title_el else ""

    container = locate_main_container(soup)
    raw_sections = split_patch_sections(container, page_title or "오버워치 패치 노트")

    records: list[dict[str, Any]] = []
    for idx, sec in enumerate(raw_sections):
        sec_title = sec.get("section_title") or ""
        sec_content = sec.get("text") or ""

        patch_date = extract_patch_date(
            f"{sec_title}\n{sec_content[:400]}\n{page_title}",
            fallback_url=source_url,
        )
        heroes = extract_heroes_and_keywords(sec_title, sec_content)

        record: dict[str, Any] = {
            "id": make_doc_id(source_url, sec_title, idx),
            "title": str(sec_title) if sec_title else "",
            "patch_date": str(patch_date) if patch_date else "",
            "heroes": heroes if isinstance(heroes, list) else [],
            "source": str(source_url) if source_url else "",
            "content": str(sec_content) if sec_content else "",
        }
        records.append(record)

    return records


# ---------------------------------------------------------------------------
# 5. 전체 크롤링 오케스트레이션 및 JSON 저장
# ---------------------------------------------------------------------------
def crawl_overwatch_patch_notes(
    start_url: str = BASE_PATCH_URL,
    start_year: int = 2026,
    start_month: int = 1,
    end_year: int | None = None,
    end_month: int | None = None,
    use_playwright_fallback: bool = False,
    delay_sec: float = REQUEST_DELAY_SEC,
) -> list[dict[str, Any]]:
    """
    초기 패치노트 페이지와 월별 아카이브 페이지를 순회하며 데이터를 수집합니다.
    """
    all_records: list[dict[str, Any]] = []
    visited_urls: set[str] = set()

    with requests.Session() as session:
        logger.info("초기 페이지 수집 시작: %s", start_url)
        index_html = get_page_html(
            start_url, session, use_playwright_fallback=use_playwright_fallback
        )
        visited_urls.add(start_url)

        discovered_links: list[str] = []
        if index_html:
            all_records.extend(parse_patch_page(index_html, start_url))
            discovered_links = discover_archive_links_from_index(index_html, start_url)
        else:
            logger.warning("초기 페이지 HTML을 가져오지 못했습니다. 생성된 월별 URL로 진행합니다.")

        generated_links = generate_archive_urls(
            start_year=start_year,
            start_month=start_month,
            end_year=end_year,
            end_month=end_month,
        )

        # 발견된 링크와 월별 아카이브 링크를 합쳐 중복 없이 순회
        target_urls: list[str] = []
        for u in discovered_links + generated_links:
            if u not in visited_urls and u not in target_urls:
                target_urls.append(u)

        logger.info("순회 대상 페이지 수: %d개", len(target_urls))

        for i, url in enumerate(target_urls, start=1):
            time.sleep(delay_sec)
            visited_urls.add(url)
            logger.info("[%d/%d] 수집 중: %s", i, len(target_urls), url)

            try:
                html = get_page_html(
                    url, session, use_playwright_fallback=use_playwright_fallback
                )
                if not html:
                    continue
                page_records = parse_patch_page(html, url)
                logger.info("  -> 추출된 청크 수: %d개", len(page_records))
                all_records.extend(page_records)
            except Exception as exc:
                # 개별 페이지 파싱/네트워크 예외가 전체 크롤링을 중단하지 않도록 방어
                logger.error("페이지 처리 중 예외 발생 (%s): %s", url, exc)
                continue

    return all_records


def save_records_to_json(records: list[dict[str, Any]], output_path: Path) -> None:
    """수집된 데이터를 UTF-8 JSON 파일로 저장합니다."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
    logger.info("JSON 저장 완료: %s (총 %d건)", output_path.resolve(), len(records))


if __name__ == "__main__":
    # 수집할 기간 설정 (예: 2026년 1월 ~ 현재 월)
    records = crawl_overwatch_patch_notes(
        start_url=BASE_PATCH_URL,
        start_year=2026,
        start_month=1,
        use_playwright_fallback=False,  # 동적 렌더링이 꼭 필요할 때 True로 변경
        delay_sec=REQUEST_DELAY_SEC,
    )

    output_file = Path("") / "overwatch_patch_notes.json"
    save_records_to_json(records, output_file)