import json
import re
from google import genai
from google.genai import types

from config import (
    EMBEDDING_DIMENSION,
    EMBEDDING_MODEL_NAME,
    EMD_PATH,
    HERO_DATA_PATH,
    MAP_DATA_PATH,
)


def parse_pct_float(pct_str):
    if not pct_str:
        return 0.0
    match = re.search(r"(\d+(?:\.\d+)?)", str(pct_str))
    return float(match.group(1)) if match else 0.0


def load_ow_documents():
    docs = []
    idx = 1

    if HERO_DATA_PATH.exists():
        with open(HERO_DATA_PATH, "r", encoding="utf-8") as f:
            for h in json.load(f):
                pick_str = str(h.get("pickrate") or "0%")
                win_str = str(h.get("winrate") or "0%")
                ban_str = str(h.get("banrate") or "0%")
                pick_val = parse_pct_float(pick_str)
                win_val = parse_pct_float(win_str)
                stat_score = min((pick_val / 50.0) * 0.5 + (win_val / 60.0) * 0.5, 1.0)
                role_group = h.get("main_sub_role", "딜러")
                name = h.get("name", "")
                position = h.get("position", "")
                region = h.get("region", "KOREA")
                tier = h.get("tier", "GRANDMASTER_AND_CHAMPION")
                description = h.get("description", "")

                docs.append({
                    "id": f"hero_{idx:03d}",
                    "doc_type": "hero",
                    "hero_name": name,
                    "mapname": "",
                    "mode_role": "",
                    "role_group": role_group,
                    "position": position,
                    "pickrate": pick_str,
                    "winrate": win_str,
                    "banrate": ban_str,
                    "stat_score": stat_score,
                    "title": f"[{role_group}] {name} ({position})",
                    "source": f"heroes.json ({region} / {tier})",
                    "content": (
                        f"영웅 이름: {name}, 대분류: {role_group}, 세부 역할군: {position}, "
                        f"픽률: {pick_str}, 승률: {win_str}, 밴률: {ban_str}, "
                        f"티어: {tier}, 지역: {region}, 설명: {description}"
                    ),
                })
                idx += 1

    if MAP_DATA_PATH.exists():
        with open(MAP_DATA_PATH, "r", encoding="utf-8") as f:
            for m in json.load(f):
                mapname = m.get("mapname", "")
                mode_role = m.get("role", "전장")
                region = m.get("region", "KOREA")
                tier = m.get("tier", "GRANDMASTER_AND_CHAMPION")
                description = m.get("description", "")

                docs.append({
                    "id": f"map_{idx:03d}",
                    "doc_type": "map",
                    "hero_name": "",
                    "mapname": mapname,
                    "mode_role": mode_role,
                    "role_group": "전장",
                    "position": "",
                    "pickrate": "",
                    "winrate": "",
                    "banrate": "",
                    "stat_score": 0.0,
                    "title": f"[전장] {mapname} ({mode_role} 모드)",
                    "source": f"maps.json ({region} / {tier})",
                    "content": (
                        f"맵 이름: {mapname}, 게임 모드: {mode_role}, "
                        f"티어: {tier}, 지역: {region}, 설명: {description}"
                    ),
                })
                idx += 1

    return docs


# 웹페이지에서 입력받은 질문에 과업을 의미하는 task를 붙여서 의도를 명확하게 한다.
def prepare_question_for_embedding(question):
    return f"task: question answering | query: {question}"


# 문서 유형에 맞춰 핵심 메타데이터와 내용을 임베딩용 문자열로 구성한다.
def prepare_document_for_embedding(document):
    doc_type = document.get("doc_type", "")
    title = document.get("title", "none")
    content = document.get("content", "")

    if doc_type == "hero":
        hero_name = document.get("hero_name", "")
        role_group = document.get("role_group", "")
        position = document.get("position", "")
        return (
            f"title: {title} | "
            f"text: 유형: {role_group} 영웅, 영웅명: {hero_name}, "
            f"역할군: {role_group}, 포지션: {position}, {content}"
        )

    if doc_type == "map":
        mapname = document.get("mapname", "")
        mode_role = document.get("mode_role", "")
        return (
            f"title: {title} | "
            f"text: 유형: 전장, 맵: {mapname}, 모드: {mode_role}, {content}"
        )

    return f"title: {title} | text: {content}"


# 임의의 text를 임베딩 벡터로 변환
def create_embedding(client, text):
    result = client.models.embed_content(
        model=EMBEDDING_MODEL_NAME,
        contents=text,
        config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIMENSION),
    )
    embedding = result.embeddings[0].values
    return embedding


# doc_index에는 문서 정보와 임베딩 벡터가 함께 들어간다.
def create_document_index(client, docs):
    doc_index = []
    print("\n=== 문서 임베딩 생성 ===")
    for index, doc in enumerate(docs, start=1):
        doc_id = doc["id"]
        title = doc.get("title", "(제목없음)")
        doc_text = prepare_document_for_embedding(doc)
        print(f"{index}/{len(docs)} {doc_id} / {title}")
        doc_embedding = create_embedding(client, doc_text)
        doc_index.append({"document": doc, "embedding": doc_embedding})
    print("\n=== 문서 임베딩 생성 완료 ===")
    return doc_index


# doc_index를 파일로 저장한다.
def save_document_index(doc_index):
    EMD_PATH.parent.mkdir(parents=True, exist_ok=True)
    index_data = {
        "embedding_model": EMBEDDING_MODEL_NAME,
        "embedding_dimension": EMBEDDING_DIMENSION,
        "item": doc_index,
    }
    with open(EMD_PATH, "w", encoding="utf-8") as f:
        json.dump(index_data, f, ensure_ascii=False)
    print("임베딩 인덱스를 저장했습니다. ", EMD_PATH)


# 지식을 임베딩 벡터로 표현한 json을 불러오기
def load_saved_index():
    with open(EMD_PATH, "r", encoding="utf-8") as f:
        index_data = json.load(f)
    return index_data


def load_or_create_doc_index(client, docs):
    if EMD_PATH.exists():
        print("저장된 임베딩 인덱스를 발견했습니다.")
        index_data = load_saved_index()
        same_model = index_data.get("embedding_model") == EMBEDDING_MODEL_NAME
        same_dim = index_data.get("embedding_dimension") == EMBEDDING_DIMENSION
        items = index_data.get("item", [])
        if same_model and same_dim and len(items) == len(docs):
            return items
        print("모델/차원/문서 수가 변경되어 임베딩 인덱스를 재생성합니다.")

    doc_index = create_document_index(client, docs)
    save_document_index(doc_index)
    return doc_index