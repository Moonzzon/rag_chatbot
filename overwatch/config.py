from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"

HERO_DATA_PATH = DATA_DIR / "heroes.json"
MAP_DATA_PATH = DATA_DIR / "maps.json"
EMD_PATH = DATA_DIR / "embedding_index.json"
ENV_PATH = BASE_DIR / ".env"

# 챗봇 기본 정보
CHATBOT_NAME = "오버워치 2 전장·딜러 코칭 챗봇"
CHATBOT_DESC = "전장 운영 포인트와 메인딜러·서브딜러 추천 영웅 및 운영 가이드를 안내합니다."

# 임베딩 설정
EMBEDDING_MODEL_NAME = "gemini-embedding-2"
EMBEDDING_DIMENSION = 768
TOP_K = 5

# 유사도 경계치 (실험을 하면서 변화시켜봅니다.)
MIN_SIMILARITY = 0.35

# 생성 모델 설정
GEMINI_MODEL_NAME = "gemini-3.1-flash-lite"
REJECTION_MESSAGE = "관련 문서가 없습니다."