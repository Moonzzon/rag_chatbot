import json
import re
import time
from pathlib import Path
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

BASE_DIR = Path(__file__).resolve().parent
HERO_OUT_PATH = BASE_DIR / "heroes.json"
MAP_OUT_PATH = BASE_DIR / "maps.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
}

DAMAGE_HERO_ROLES = {
    # 서브딜러 (측면 공격수, 암살자, 투사체)
    "트레이서": {"position": "측면 공격수", "main_sub_role": "서브딜러"},
    "솜브라": {"position": "측면 공격수", "main_sub_role": "서브딜러"},
    "시온": {"position": "측면 공격수", "main_sub_role": "서브딜러"},
    "겐지": {"position": "암살자", "main_sub_role": "서브딜러"},
    "리퍼": {"position": "암살자", "main_sub_role": "서브딜러"},
    "파라": {"position": "투사체", "main_sub_role": "서브딜러"},
    "에코": {"position": "투사체", "main_sub_role": "서브딜러"},
    "한조": {"position": "투사체", "main_sub_role": "서브딜러"},
    "정크랫": {"position": "투사체", "main_sub_role": "서브딜러"},
    "메이": {"position": "투사체", "main_sub_role": "서브딜러"},
    "토르비욘": {"position": "투사체", "main_sub_role": "서브딜러"},
    "바스티온": {"position": "투사체", "main_sub_role": "서브딜러"},
    "시메트라": {"position": "투사체", "main_sub_role": "서브딜러"},
    "벤처": {"position": "투사체", "main_sub_role": "서브딜러"},
    "프레야": {"position": "투사체", "main_sub_role": "서브딜러"},
    "벤데타": {"position": "투사체", "main_sub_role": "서브딜러"},
    "안란": {"position": "투사체", "main_sub_role": "서브딜러"},
    "엠레": {"position": "투사체", "main_sub_role": "서브딜러"},
    "시에라": {"position": "투사체", "main_sub_role": "서브딜러"},
    # 메인딜러 (명사수)
    "캐서디": {"position": "명사수", "main_sub_role": "메인딜러"},
    "위도우메이커": {"position": "명사수", "main_sub_role": "메인딜러"},
    "애쉬": {"position": "명사수", "main_sub_role": "메인딜러"},
    "소전": {"position": "명사수", "main_sub_role": "메인딜러"},
    "솔저: 76": {"position": "명사수", "main_sub_role": "메인딜러"},
    "솔저76": {"position": "명사수", "main_sub_role": "메인딜러"},
}

OW_MAPS = [
    "남극 반도", "네팔", "리장 타워", "부산", "사모아", "오아시스", "일리오스",
    "지브롤터", "도라도", "루트 66", "리알토", "서킷 로얄", "샴발리 수도원", "쓰레기촌", "하바나",
    "눔바니", "미드타운", "블리자드 월드", "아이헨발데", "왕의 길", "파라이수", "할리우드",
    "뉴 퀸 스트리트", "룬다사피", "이스페란사", "콜로세오",
    "뉴 정크 시티", "수라바사",
    "아누비스의 왕좌", "하나오카",
]

HERO_GUIDE_TEXT = {
    "캐서디": "중거리 라인 유지와 측면 진입 차단 능력이 뛰어남. 고지대·엄폐물 교전에서 안정적인 딜링 가능.",
    "트레이서": "기동력을 살려 측면·후방 시선을 끌고 교전 변수를 만드는 역할. 엄폐물과 우회 경로가 있는 전장에서 효율적.",
    "소전": "레일건 압박과 기동성을 바탕으로 원·중거리 교전 주도권 확보에 유리함.",
    "겐지": "고지대 접근과 연계 진입에 강하며, 적 원거리 딜러·지원가 압박에 활용됨.",
    "위도우메이커": "긴 시야선과 고지대 각에서 강력한 압박이 가능하며, 안전한 사격각 확보가 중요함.",
    "애쉬": "중·원거리 견제와 다이너마이트 광역 압박, 거점 교전 변수 창출에 적합함.",
}

MAP_GUIDE_TEXT = {
    "할리우드": "혼합 전장. 1거점 고지대 발코니와 중앙 건물 장악, 화물 이동 구간의 골목 엄폐물 및 측면 동선 활용이 핵심.",
    "왕의 길": "혼합 전장. 1거점 고지대·중앙 통제와 화물 구간의 좁은 길목·개방 구간 거리 조절이 중요.",
    "아이헨발데": "혼합 전장. 1거점 다리·고지대 선점과 성문 돌파, 이후 건물 내부·외곽 동선 활용이 핵심.",
    "지브롤터": "호위 전장. 수직 고지대 활용도가 높아 기동성과 고지대 각을 잡는 영웅 효율이 높음.",
}


def get_soup(url, wait_sec=3.5):
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument(f"user-agent={HEADERS['User-Agent']}")

    driver = webdriver.Chrome(options=options)
    try:
        driver.get(url)
        time.sleep(wait_sec)
        return BeautifulSoup(driver.page_source, "html.parser")
    finally:
        driver.quit()


def parse_percentages(text):
    return re.findall(r"\d+(?:\.\d+)?%", text)


def crawl_heroes():
    url = "https://owtics.gg/ko-KR/hero?region=KOREA&tier=GRANDMASTER_AND_CHAMPION"
    print(f"[크롤링] 딜러 영웅 데이터 수집: {url}")
    soup = get_soup(url)
    heroes = []

    rows = soup.select("table tbody tr") or soup.select("div[class*='grid'] > div")
    exclude_keywords = ["돌격", "탱커", "지원", "힐러", "Tank", "Support"]

    for row in rows:
        try:
            full_text = row.get_text(separator=" | ")
            if any(ex.lower() in full_text.lower() for ex in exclude_keywords):
                continue

            items = [t.strip() for t in full_text.split("|") if t.strip()]
            if len(items) < 2:
                continue

            found_name = ""
            for item in items:
                clean = item.replace("·", "").strip()
                for hero_name in DAMAGE_HERO_ROLES:
                    if hero_name.lower() == clean.lower():
                        found_name = hero_name
                        break
                if found_name:
                    break

            if not found_name or any(h["name"] == found_name for h in heroes):
                continue

            role_info = DAMAGE_HERO_ROLES[found_name]
            pcts = parse_percentages(full_text)
            pickrate = pcts[0] if len(pcts) >= 1 else ""
            winrate = pcts[1] if len(pcts) >= 2 else ""
            banrate = pcts[2] if len(pcts) >= 3 else ""

            guide = HERO_GUIDE_TEXT.get(
                found_name,
                f"{role_info['main_sub_role']}({role_info['position']}) 역할로 교전 거리와 라인 압박을 수행하는 영웅."
            )

            heroes.append({
                "name": found_name,
                "position": role_info["position"],
                "main_sub_role": role_info["main_sub_role"],
                "pickrate": pickrate,
                "winrate": winrate,
                "banrate": banrate,
                "region": "KOREA",
                "tier": "GRANDMASTER_AND_CHAMPION",
                "description": f"{found_name}은(는) {role_info['main_sub_role']}({role_info['position']}) 포지션입니다. 운영 가이드: {guide}",
            })
        except Exception:
            continue

    return heroes


def crawl_maps():
    url = "https://owtics.gg/ko-KR/map?region=KOREA&tier=GRANDMASTER_AND_CHAMPION"
    print(f"[크롤링] 맵 데이터 수집: {url}")
    soup = get_soup(url)
    maps = []
    valid_roles = ["쟁탈", "점령", "호위", "혼합", "플래시포인트", "밀어내기", "전장"]

    for el in soup.find_all(True):
        text = el.get_text(strip=True)
        if not text or len(text) > 25:
            continue

        matched_map = next((m for m in OW_MAPS if m in text), "")
        if not matched_map or any(item["mapname"] == matched_map for item in maps):
            continue

        parent_text = el.parent.get_text(separator=" | ") if el.parent else text
        role_val = next((r for r in valid_roles if r in parent_text), "전장")
        guide = MAP_GUIDE_TEXT.get(
            matched_map,
            f"{matched_map} ({role_val} 모드) 전장. 거점 선점과 시야·엄폐물 활용이 중요."
        )

        maps.append({
            "mapname": matched_map,
            "role": role_val,
            "region": "KOREA",
            "tier": "GRANDMASTER_AND_CHAMPION",
            "description": f"{matched_map} 맵은 {role_val} 모드 전장입니다. {guide}",
        })

    return maps


if __name__ == "__main__":
    hero_list = crawl_heroes()
    with open(HERO_OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(hero_list, f, ensure_ascii=False, indent=4)
    print(f"저장 완료 -> {HERO_OUT_PATH} ({len(hero_list)}개)")

    map_list = crawl_maps()
    with open(MAP_OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(map_list, f, ensure_ascii=False, indent=4)
    print(f"저장 완료 -> {MAP_OUT_PATH} ({len(map_list)}개)")