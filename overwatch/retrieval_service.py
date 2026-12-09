import math
from config import TOP_K
from embedding_service import create_embedding, prepare_question_for_embedding


# 유사도를 계산하기 위한 코사인 유사도 코드
def cosine_similarity(vector_a, vector_b):
    dot_product = 0
    magnitude_a = 0
    magnitude_b = 0

    for element_a, element_b in zip(vector_a, vector_b):
        dot_product += element_a * element_b
        magnitude_a += element_a * element_a
        magnitude_b += element_b * element_b

    magnitude_a = math.sqrt(magnitude_a)
    magnitude_b = math.sqrt(magnitude_b)

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    similarity = dot_product / (magnitude_a * magnitude_b)
    return similarity


# 질문 임베딩과 문서 임베딩의 코사인 유사도를 계산해 상위 top_k개 문서를 반환한다.
def retrieve_docs_by_embedding(client, doc_index, question, top_k=TOP_K):
    question_text = prepare_question_for_embedding(question)
    question_embedding = create_embedding(client, question_text)
    retrieval_result = []

    for idx_item in doc_index:
        document = idx_item["document"]
        doc_embedding = idx_item["embedding"]
        similarity = cosine_similarity(question_embedding, doc_embedding)
        retrieval_result.append(
            {"similarity": similarity, "document": document}
        )

    retrieval_result.sort(key=lambda result: result["similarity"], reverse=True)
    top_results = retrieval_result[:top_k]

    print("\n=== 상위 검색 문서 (코사인 유사도 기준) ===")
    for rank, item in enumerate(top_results, start=1):
        doc = item["document"]
        print(
            f"{rank}. [{doc.get('id')}] {doc.get('title')} "
            f"| similarity: {item['similarity']:.4f}"
        )

    return top_results


# 최소 유사도(min_similarity) 이상인 문서만 남긴다.
def filter_results_by_similarity(retrieval_results, min_similarity):
    filtered_results = []
    for result in retrieval_results:
        if result["similarity"] >= min_similarity:
            filtered_results.append(result)
    return filtered_results