from google import genai
from google.genai import types
from config import GEMINI_MODEL_NAME, REJECTION_MESSAGE

SYSTEM_PROMPT = f"""
너는 오버워치 패치노트 안내 RAG 챗봇이다.

다음 원칙을 반드시 지켜서 대답한다.

1. 제공된 참고 문서에 명시된 정보만 사용한다.
2. 참고 문서에 없는 내용은 추측하지 않는다.
3. 질문에 직접 답할 정보가 참고 문서에 없다면 반드시 다음 문장으로 답한다.

    {REJECTION_MESSAGE}

4. 일반 지식이나 외부 정보를 추가하지 않는다.
5. 답변은 한국어로 구체적이고 상세하게 작성한다.
6. 변경 수치, 대상 영웅이나 모드, 세부 조건 등 참고 문서에 있는 핵심 내용을 생략하지 말고 항목별로 정리한다.
7. 답변에 사용한 문서의 제목이나 ID(가능하면 패치 일자도 함께)를 표시한다.
8. 답변을 표시할 때는 문맥과 내용 성격에 맞게 아래와 같이 목차를 나누어 정리한다. (단, 참고 문서에 해당 내용이 없는 목차는 생략한다.)
   1. 영웅 패치
   2. 모드 패치
   3. 버그 패치
"""


def generate_answer(client, question, reference_context):
    # client : Google Gen AI 클라이언트
    # question : 질문(문자열)
    # reference_context : 임베딩 유사도 높은 TOP_K개 이하 문서의 내용 (문자열)

    user_prompt = f"""
                    다음 참고 문서를 검토하고 사용자 질문에 답하세요,
                    참고 문서에 질문에 직접 답할 정보가 있는 경우에만 답변하세요.
                    직접적인 근거가 없다면 반드시 다음 문장으로 답하세요.
                    {REJECTION_MESSAGE}

                    [참고문서]
                    {reference_context}

                    [사용자 질문]
                    {question}

                    """

    response = client.models.generate_content(
        model=GEMINI_MODEL_NAME,
        contents=user_prompt,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT)
    )
    return response.text