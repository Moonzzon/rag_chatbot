import os
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

# A0 규격 (단위: pt, 1 inch = 72 pt, 841mm x 1189mm)
A0_WIDTH = 841 * 72 / 25.4
A0_HEIGHT = 1189 * 72 / 25.4

# 컬러 팔레트
BG_MAIN = HexColor("#F1F5F9")
BG_HEADER = HexColor("#0F172A")
ACCENT_BLUE = HexColor("#2563EB")
ACCENT_TEAL = HexColor("#0D9488")
ACCENT_INDIGO = HexColor("#4F46E5")
ACCENT_EMERALD = HexColor("#059669")
CARD_BG = HexColor("#FFFFFF")
BORDER_GRAY = HexColor("#CBD5E1")
TEXT_DARK = HexColor("#0F172A")
TEXT_MUTED = HexColor("#475569")
TEXT_LIGHT = HexColor("#F8FAFC")


def register_korean_font():
    """시스템 한글 폰트를 등록하고 폰트 이름을 반환합니다."""
    candidates = [
        ("Malgun", "C:/Windows/Fonts/malgun.ttf"),
        ("MalgunBold", "C:/Windows/Fonts/malgunbd.ttf"),
        ("NanumGothic", "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"),
        ("AppleGothic", "/System/Library/Fonts/Supplemental/AppleGothic.ttf"),
    ]
    regular_name = "Helvetica"
    bold_name = "Helvetica-Bold"

    for name, path in candidates:
        if os.path.exists(path):
            pdfmetrics.registerFont(TTFont(name, path))
            if "Bold" in name:
                bold_name = name
            else:
                regular_name = name

    if bold_name == "Helvetica-Bold" and regular_name != "Helvetica":
        bold_name = regular_name
    return regular_name, bold_name


def draw_wrapped_text(c, text, x, y, max_width, font_name, font_size, color, leading):
    """줄바꿈을 적용해 텍스트를 그리고 마지막 y좌표를 반환합니다."""
    c.setFont(font_name, font_size)
    c.setFillColor(color)

    lines = []
    for paragraph in text.split("\n"):
        if not paragraph.strip():
            lines.append("")
            continue
        current = ""
        for ch in paragraph:
            test = current + ch
            if pdfmetrics.stringWidth(test, font_name, font_size) <= max_width:
                current = test
            else:
                lines.append(current)
                current = ch
        if current:
            lines.append(current)

    cur_y = y
    for line in lines:
        if line == "":
            cur_y -= leading * 0.55
        else:
            c.drawString(x, cur_y, line)
            cur_y -= leading
    return cur_y


def draw_card(c, x, y, w, h, title, accent_color, font_bold):
    """포스터 섹션 카드를 그립니다."""
    c.setFillColor(CARD_BG)
    c.setStrokeColor(BORDER_GRAY)
    c.setLineWidth(2)
    c.roundRect(x, y, w, h, radius=18, fill=1, stroke=1)

    header_h = 66
    c.setFillColor(accent_color)
    c.roundRect(x, y + h - header_h, w, header_h, radius=18, fill=1, stroke=0)
    c.rect(x, y + h - header_h, w, header_h - 18, fill=1, stroke=0)

    c.setFont(font_bold, 29)
    c.setFillColor(TEXT_LIGHT)
    c.drawString(x + 28, y + h - 44, title)
    return y + h - header_h - 28


def draw_flow_box(c, x, y, w, h, step_label, desc, border_col, font_reg, font_bold):
    """파이프라인 단계 박스를 그립니다."""
    c.setFillColor(HexColor("#F8FAFC"))
    c.setStrokeColor(border_col)
    c.setLineWidth(3)
    c.roundRect(x, y, w, h, radius=14, fill=1, stroke=1)

    c.setFont(font_bold, 23)
    c.setFillColor(border_col)
    c.drawCentredString(x + w / 2, y + h - 38, step_label)

    draw_wrapped_text(
        c,
        desc,
        x + 16,
        y + h - 74,
        w - 32,
        font_reg,
        19,
        TEXT_DARK,
        26,
    )


def build_overwatch_rag_poster(output_path="overwatch_rag_poster_a0.pdf"):
    font_reg, font_bold = register_korean_font()
    c = canvas.Canvas(output_path, pagesize=(A0_WIDTH, A0_HEIGHT))
    c.setTitle("오버워치 패치노트 안내 RAG 챗봇 - A0 포스터")

    # 전체 배경
    c.setFillColor(BG_MAIN)
    c.rect(0, 0, A0_WIDTH, A0_HEIGHT, fill=1, stroke=0)

    margin = 68
    content_w = A0_WIDTH - margin * 2

    # 1. 상단 배너 헤더
    banner_h = 315
    banner_y = A0_HEIGHT - margin - banner_h
    c.setFillColor(BG_HEADER)
    c.roundRect(margin, banner_y, content_w, banner_h, radius=24, fill=1, stroke=0)

    c.setFont(font_bold, 21)
    c.setFillColor(HexColor("#60A5FA"))
    c.drawString(margin + 44, banner_y + banner_h - 54, "OVERWATCH PATCH NOTES RAG CHATBOT")

    c.setFont(font_bold, 54)
    c.setFillColor(TEXT_LIGHT)
    c.drawString(margin + 44, banner_y + banner_h - 128, "오버워치 패치노트 안내 RAG 챗봇")

    c.setFont(font_reg, 26)
    c.setFillColor(HexColor("#CBD5E1"))
    c.drawString(
        margin + 44,
        banner_y + banner_h - 184,
        "283건 패치노트 기반 근거 중심 질의응답 · 768차원 벡터 검색 · 출처 및 목차 구조화",
    )

    c.setFont(font_reg, 21)
    c.setFillColor(HexColor("#94A3B8"))
    c.drawString(
        margin + 44,
        banner_y + 34,
        "데이터: overwatch_patch_notes.json | 인덱스: ow_embedding_index.json | 임베딩: gemini-embedding-2",
    )

    # 2. 상단 KPI 스트립 (3개 핵심 지표)
    kpi_h = 180
    kpi_gap = 28
    kpi_w = (content_w - kpi_gap * 2) / 3
    kpi_y = banner_y - 30 - kpi_h

    kpis = [
        ("패치노트 문서 규모", "283 건", "id·title·patch_date·heroes·source·content", ACCENT_BLUE),
        ("벡터 임베딩 차원", "768 Dim", "gemini-embedding-2 기반 인덱스 재사용", ACCENT_TEAL),
        ("시스템 응답 규칙", "8 Rules", "문서 근거 기반 답변·출처 표기·없으면 거절", ACCENT_INDIGO),
    ]

    for idx, (label, big_val, sub, col) in enumerate(kpis):
        kx = margin + idx * (kpi_w + kpi_gap)
        c.setFillColor(CARD_BG)
        c.setStrokeColor(col)
        c.setLineWidth(3)
        c.roundRect(kx, kpi_y, kpi_w, kpi_h, radius=16, fill=1, stroke=1)

        c.setFont(font_bold, 21)
        c.setFillColor(TEXT_MUTED)
        c.drawString(kx + 28, kpi_y + kpi_h - 40, label)

        c.setFont(font_bold, 50)
        c.setFillColor(col)
        c.drawString(kx + 28, kpi_y + kpi_h - 102, big_val)

        c.setFont(font_reg, 20)
        c.setFillColor(TEXT_DARK)
        c.drawString(kx + 28, kpi_y + 28, sub)

    # 3. 중단 2열 카드 (좌: 문제 정의 & 목표 / 우: 핵심 구현 & 지침)
    mid_h = 660
    col_gap = 32
    col_w = (content_w - col_gap) / 2
    mid_y = kpi_y - 34 - mid_h

    left_body_y = draw_card(
        c, margin, mid_y, col_w, mid_h, "01. 문제 정의 및 해결 목표", ACCENT_BLUE, font_bold
    )
    left_text = (
        "• 기존 탐색의 한계:\n"
        "  시즌·영웅·날짜별로 흩어진 긴 패치노트에서 원하는\n"
        "  변경점과 출처를 빠르게 찾기 어려움.\n\n"
        "• 환각(Hallucination) 방지:\n"
        "  제공된 패치노트 문서 근거만으로 답하고,\n"
        "  근거가 없으면 '제공된 문서에서는 확인할 수 없습니다.'\n"
        "  라고 안내해 잘못된 정보 생성을 차단.\n\n"
        "• 차별화 포인트:\n"
        "  사전 구축 벡터 인덱스로 관련 문서를 자동 검색해\n"
        "  핵심 변경 수치와 문서 출처를 함께 제공."
    )
    draw_wrapped_text(
        c, left_text, margin + 30, left_body_y, col_w - 60, font_reg, 23, TEXT_DARK, 34
    )

    right_x = margin + col_w + col_gap
    right_body_y = draw_card(
        c, right_x, mid_y, col_w, mid_h, "02. 핵심 구현 및 프롬프트 지침", ACCENT_TEAL, font_bold
    )
    right_text = (
        "• 안정적 인덱싱(embedding_service.py):\n"
        "  283건 일괄 변환 시 429 한도 초과 방지를 위해\n"
        "  대기 후 재시도 및 ow_embedding_index.json 캐싱 적용.\n\n"
        "• 메타데이터 전달(app.py):\n"
        "  참고 문서와 함께 patch_date·heroes 정보를 전달.\n\n"
        "• 구조화 출력 지침(llm_service.py):\n"
        "  8가지 규칙으로 수치·조건을 상세 정리하고\n"
        "  1. 영웅 패치 / 2. 모드 패치 / 3. 버그 패치\n"
        "  목차(해당 내용 없으면 생략)로 출력."
    )
    draw_wrapped_text(
        c, right_text, right_x + 30, right_body_y, col_w - 60, font_reg, 23, TEXT_DARK, 34
    )

    # 4. 지식 구축 및 RAG 처리 흐름 카드 (전체 너비)
    flow_card_h = 460
    flow_card_y = mid_y - 34 - flow_card_h
    flow_body_y = draw_card(
        c,
        margin,
        flow_card_y,
        content_w,
        flow_card_h,
        "03. 지식 구축 및 RAG 처리 파이프라인",
        ACCENT_INDIGO,
        font_bold,
    )

    box_gap = 62
    box_w = (content_w - 64 - box_gap * 3) / 4
    box_h = 245
    box_y = flow_body_y - box_h + 12

    steps = [
        (
            "1. 문서 로드",
            "app.py 시작 시\n283건 패치노트 JSON\n(id, title, date, heroes)",
            ACCENT_BLUE,
        ),
        (
            "2. 텍스트 결합·임베딩",
            "주요 필드 결합 후\ngemini-embedding-2로\n768차원 벡터 생성",
            ACCENT_TEAL,
        ),
        (
            "3. 인덱스 저장·조회",
            "ow_embedding_index.json\n저장·재사용 및 질문과\n유사 문서 검색",
            ACCENT_INDIGO,
        ),
        (
            "4. 근거 기반 답변 생성",
            "SYSTEM_PROMPT 8규칙\n적용, 목차·수치·출처\n(ID/날짜) 포함 응답",
            ACCENT_EMERALD,
        ),
    ]

    for i, (st_title, st_desc, st_col) in enumerate(steps):
        bx = margin + 32 + i * (box_w + box_gap)
        draw_flow_box(c, bx, box_y, box_w, box_h, st_title, st_desc, st_col, font_reg, font_bold)
        if i < len(steps) - 1:
            arrow_x = bx + box_w + 14
            arrow_y = box_y + box_h / 2
            c.setFont(font_bold, 36)
            c.setFillColor(TEXT_MUTED)
            c.drawString(arrow_x, arrow_y - 12, "→")

    # 5. 하단 2열 카드 (좌: Golden QA 테스트 결과 / 우: 인사이트 및 향후 개선)
    bot_h = flow_card_y - 34 - margin
    bot_y = margin

    bot_left_y = draw_card(
        c, margin, bot_y, col_w, bot_h, "04. Golden QA 검증 결과", ACCENT_EMERALD, font_bold
    )
    bot_left_text = (
        "• Golden QA 1 (2026 하위 역할·경쟁전/전장 변경):\n"
        "  돌격·공격·지원 하위 역할 지속 효과, 경쟁전 선호/금지\n"
        "  규칙, 전장·리플레이 변경을 요약하고 없는 버그 패치\n"
        "  항목은 미확인으로 정확히 구분.\n\n"
        "• Golden QA 2 (2026 캐서디 변경점):\n"
        "  2026-10·08·02 패치별 궁극기/특전/쿨타임 수치와\n"
        "  문서 ID(ow_patch_...)를 누락 없이 제시."
    )
    draw_wrapped_text(
        c, bot_left_text, margin + 30, bot_left_y, col_w - 60, font_reg, 22, TEXT_DARK, 32
    )

    bot_right_y = draw_card(
        c, right_x, bot_y, col_w, bot_h, "05. 회고 및 향후 개선 방향", HexColor("#334155"), font_bold
    )
    bot_right_text = (
        "• 핵심 인사이트:\n"
        "  단순 문서 교체를 넘어 도메인 특성에 맞춘 검색 텍스트,\n"
        "  프롬프트 지침, MIN_SIMILARITY 임계값, 인덱스 캐싱\n"
        "  및 429 재시도 처리가 답변 품질과 안정성을 좌우함.\n\n"
        "• 향후 개선 과제:\n"
        "  패치 날짜·영웅명 기반 필터링 고도화 및\n"
        "  한·영 혼용 패치노트 본문 검색 정확도 개선."
    )
    draw_wrapped_text(
        c, bot_right_text, right_x + 30, bot_right_y, col_w - 60, font_reg, 22, TEXT_DARK, 32
    )

    c.showPage()
    c.save()
    print(f"A0 포스터 PDF 생성 완료: {output_path}")


if __name__ == "__main__":
    build_overwatch_rag_poster("overwatch_rag_poster_a0.pdf")