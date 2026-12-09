import json
import math
import time
from google import genai
from google.genai import types
from google.genai.errors import ClientError

from config import EMBEDDING_DIMENSION,EMBEDDING_MODEL_NAME,EMD_PATH

#웹페이지에서 입력받은 질문에 과업을 의미하는 task를 붙여서 의도를 명확하게 한다.
def prepare_question_for_embedding(question):
    return(
        f"task:question answering | query:{question}"
    )

#지식에 담겨있는 문서에서 패치노트 필드를 추출하여 문자열로 만듦
def prepare_document_for_embedding(document):
    title=document.get("title","none")
    patch_date=document.get("patch_date","none")
    heroes=", ".join(document.get("heroes") or []) or "none"
    content=document["content"]
    return(
        f"title:{title} |"
        f"patch_date:{patch_date} |"
        f"heroes:{heroes} |"
        f"text:{content}"
    )

#임의의 text(질문,지식의 문서도 될 수 있음)를 임베딩 벡터로 변환
def create_embedding(client,text):
    while True:
        try:
            result=client.models.embed_content(
                model=EMBEDDING_MODEL_NAME,contents=text,
                config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIMENSION)
            )
            embedding=result.embeddings[0].values
            return embedding
        except ClientError as e:
            if e.code == 429:
                print("임베딩 한도 초과(429) - 20초 대기 후 재시도합니다.")
                time.sleep(20)
            else:
                raise

#유사도를 계산하기 위한 코사인 유사도 코드
def cosine_similarity(vector_a,vector_b):
    dot_product=0
    magnitude_a=0
    magnitude_b=0

    for element_a,element_b in zip(vector_a,vector_b):
        dot_product+=element_a*element_b
        magnitude_a+=element_a*element_a
        magnitude_b+=element_b*element_b

    magnitude_a=math.sqrt(magnitude_a)
    magnitude_b=math.sqrt(magnitude_b)

    if magnitude_a==0 or magnitude_b==0: return 0.0

    similarity=dot_product/(magnitude_a*magnitude_b)
    return similarity

def create_document_index(client,docs):
    doc_index=[]
    print("\n=== 문서 임베딩 생성 ===")
    for index,doc in enumerate(docs,start=1):
        doc_id=doc["id"]
        title=doc.get("title","(제목없음)")
        doc_text=prepare_document_for_embedding(doc)
        print(f"{index}/{len(docs)} {doc_id}/{title}")
        doc_embedding=create_embedding(client,doc_text)
        doc_index.append(
            {"document": doc,"embedding":doc_embedding}
        )
        time.sleep(1.5)
    print("\n===문서 임베딩 생성 완료 ===")
    return doc_index

#doc_index를 파일로 저장한다.
def save_document_index(doc_index):
    index_data = {
        "embedding_model" : EMBEDDING_MODEL_NAME,
        "embedding_dimension" : EMBEDDING_DIMENSION,
        "item" : doc_index
    }

    with open(EMD_PATH,"w",encoding="utf-8") as f:
        json.dump(index_data,f,ensure_ascii=False)

    print("임베딩 인덱스를 저장했습니다. ",EMD_PATH)

#지식을 임베딩 벡터로 표현한 json을 불러오기
def load_saved_index():
    with open(EMD_PATH,"r",encoding="utf-8") as f:
        index_data = json.load(f)
    return index_data

def load_or_create_doc_index(client,docs):
    if EMD_PATH.exists(): #임베딩 벡터 파일이 있는경우
        print("저장된 임베딩 인덱스를 발견했습니다.")
        index_data = load_saved_index()
        return index_data['item']
    doc_index = create_document_index(client,docs)
    save_document_index(doc_index)
    return doc_index