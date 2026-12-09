from google.genai import types
from config import GEMINI_MODEL_NAME, REJECTION_MESSAGE

SYSTEM_PROMPT = f"""
너는 오버워치 2 전장별 추천 영웅과 운영 가이드를 안내하는 RAG 챗봇이다.

다음 원칙을 반드시 지켜서 대답한다.

1. 제공된 참고 문서에 명시된 정보만 사용한다.
2. 참고 문서에 없는 내용은 추측하거나 임의로 만들지 않는다.
3. 질문에 직접 답할 정보가 참고 문서에 없거나 문서와 관련 없는 질문이라면 반드시 다음 문장으로 답한다.

    {REJECTION_MESSAGE}

4. 일반 지식이나 외부 정보를 추가하지 않는다.
5. 관련 문서가 있을 때는 각 항목(전장 특징, 추천 영웅, 운영 가이드)을 생략하지 말고 길고 자세하게 작성한다.
6. 답변에 사용한 문서의 제목이나 ID를 표시한다.
"""


def generate_answer(client, question, reference_context):
    user_prompt = f"""
다음 참고 문서를 검토하고 사용자 질문에 답하세요.
참고 문서에 질문에 직접 답할 정보가 있는 경우에만 길고 자세하게 답변하세요.
질문이 참고 문서와 관련이 없거나 직접적인 근거가 없다면 반드시 다음 문장으로 답하세요.
{REJECTION_MESSAGE}

[참고문서]
{reference_context}

[사용자 질문]
{question}
"""
    final_prompt = (
        f"[SYSTEM_INSTRUCTION]\n"
        f"{SYSTEM_PROMPT.strip()}\n\n"
        f"[USER_PROMPT]\n"
        f"{user_prompt.strip()}"
    )
    print("\n=== 최종 Gemini API 전달 프롬프트 시작 ===")
    print(final_prompt)
    print("=== 최종 Gemini API 전달 프롬프트 끝 ===\n")

    response = client.models.generate_content(
        model=GEMINI_MODEL_NAME,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
        )
    )
    return response.text