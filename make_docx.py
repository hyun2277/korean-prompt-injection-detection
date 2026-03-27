"""
논문_초안_더미.md → 학술 논문 양식 .docx 변환
한글 2022에서 열면 바로 .hwp로 저장 가능
"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import re

MD_PATH  = r"C:\Users\sh050\Desktop\3-1 캡스톤\논문\논문_초안_더미.md"
OUT_PATH = r"C:\Users\sh050\Desktop\3-1 캡스톤\논문\논문_초안_양식.docx"

# ── 공통 폰트 ──────────────────────────────────────────────────
FONT_KO  = "바탕"       # 한글 본문
FONT_EN  = "Times New Roman"   # 영문·숫자
FONT_CODE = "Courier New"


def set_run_font(run, size_pt, bold=False, color=None, code=False):
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    if code:
        run.font.name = FONT_CODE
    else:
        run.font.name = FONT_EN
        run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_KO)
    if color:
        run.font.color.rgb = RGBColor(*color)


def set_para_format(para, line_spacing=180, space_before=0, space_after=0,
                    align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    pf = para.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing       = Pt(line_spacing / 10)   # 180 → 18pt (10pt×1.8)
    pf.space_before       = Pt(space_before)
    pf.space_after        = Pt(space_after)
    pf.alignment          = align


def add_heading(doc, text, level):
    para = doc.add_paragraph()
    run  = para.add_run(text)
    if level == 1:
        set_run_font(run, 16, bold=True)
        set_para_format(para, 240, space_before=12, space_after=6,
                        align=WD_ALIGN_PARAGRAPH.CENTER)
    elif level == 2:
        set_run_font(run, 13, bold=True)
        set_para_format(para, 200, space_before=10, space_after=4,
                        align=WD_ALIGN_PARAGRAPH.LEFT)
    elif level == 3:
        set_run_font(run, 11, bold=True)
        set_para_format(para, 180, space_before=6, space_after=2,
                        align=WD_ALIGN_PARAGRAPH.LEFT)
    else:  # H4
        set_run_font(run, 10, bold=True)
        set_para_format(para, 180, space_before=4, space_after=2,
                        align=WD_ALIGN_PARAGRAPH.LEFT)
    return para


def add_body(doc, text, size=10):
    para = doc.add_paragraph()
    run  = para.add_run(text)
    set_run_font(run, size)
    set_para_format(para, 180, space_before=0, space_after=2)
    return para


def add_body_mixed(doc, raw_text, size=10):
    """**굵게** 인라인 처리"""
    para = doc.add_paragraph()
    set_para_format(para, 180, space_before=0, space_after=2)
    parts = re.split(r'(\*\*.*?\*\*)', raw_text)
    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            run = para.add_run(part[2:-2])
            set_run_font(run, size, bold=True)
        else:
            run = para.add_run(part)
            set_run_font(run, size)
    return para


def add_code_block(doc, lines):
    for line in lines:
        para = doc.add_paragraph()
        run  = para.add_run(line if line else " ")
        run.font.name  = FONT_CODE
        run.font.size  = Pt(9)
        run.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
        pf = para.paragraph_format
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.line_spacing      = Pt(14)
        pf.space_before      = Pt(0)
        pf.space_after       = Pt(0)
        # 배경: 연회색 음영
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:fill"), "F2F2F2")
        para._element.get_or_add_pPr().append(shd)


def parse_table_rows(raw_rows):
    """마크다운 표 파싱 → [[cell, cell, ...], ...]"""
    result = []
    for row in raw_rows:
        if re.match(r'^\|[-|: ]+\|$', row.strip()):
            continue
        cells = [c.strip() for c in row.strip().strip('|').split('|')]
        result.append(cells)
    return result


def add_table(doc, raw_rows):
    rows = parse_table_rows(raw_rows)
    if not rows:
        return
    ncol = max(len(r) for r in rows)
    nrow = len(rows)

    tbl = doc.add_table(rows=nrow, cols=ncol)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"

    for r_idx, row in enumerate(rows):
        for c_idx in range(ncol):
            cell_text = row[c_idx] if c_idx < len(row) else ""
            # **bold** 제거 후 텍스트
            clean = re.sub(r'\*\*(.+?)\*\*', r'\1', cell_text)
            # ✅ ❌ 등 기호
            cell = tbl.cell(r_idx, c_idx)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            para = cell.paragraphs[0]
            run  = para.add_run(clean)
            is_header = r_idx == 0
            set_run_font(run, 9, bold=is_header)
            pf = para.paragraph_format
            pf.alignment          = WD_ALIGN_PARAGRAPH.CENTER
            pf.line_spacing_rule  = WD_LINE_SPACING.EXACTLY
            pf.line_spacing       = Pt(14)
            pf.space_before       = Pt(1)
            pf.space_after        = Pt(1)

    # 헤더 행 배경색 (연파랑)
    for cell in tbl.rows[0].cells:
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"),   "clear")
        shd.set(qn("w:fill"),  "D6E4F0")
        shd.set(qn("w:color"), "auto")
        cell._tc.get_or_add_tcPr().append(shd)


def add_hr(doc):
    para = doc.add_paragraph()
    # 단락 아래 테두리선
    pPr  = para._element.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"),   "single")
    bottom.set(qn("w:sz"),    "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "888888")
    pBdr.append(bottom)
    pPr.append(pBdr)
    pf = para.paragraph_format
    pf.space_before = Pt(4)
    pf.space_after  = Pt(4)


def clean_inline(text):
    """마크다운 인라인 기호 제거"""
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*',     r'\1', text)
    text = re.sub(r'`(.+?)`',       r'\1', text)
    return text


# ── 페이지 여백 설정 ────────────────────────────────────────────
def set_margins(doc, top=3.0, bottom=3.0, left=3.0, right=2.5):
    """cm 단위"""
    for section in doc.sections:
        section.top_margin    = Cm(top)
        section.bottom_margin = Cm(bottom)
        section.left_margin   = Cm(left)
        section.right_margin  = Cm(right)


# ── 메인 변환 ──────────────────────────────────────────────────
def convert(md_path, out_path):
    doc = Document()
    set_margins(doc)

    # 기본 Normal 스타일 조정
    style = doc.styles["Normal"]
    style.font.name = FONT_EN
    style.element.rPr.rFonts.set(qn("w:eastAsia"), FONT_KO)
    style.font.size = Pt(10)

    with open(md_path, "r", encoding="utf-8") as f:
        content = f.read()

    lines = content.split("\n")
    i = 0

    while i < len(lines):
        line = lines[i]

        # 빈 줄
        if line.strip() == "":
            i += 1
            continue

        # > 인용 (작성 가이드) → 건너뜀
        if line.strip().startswith(">"):
            i += 1
            continue

        # 구분선
        if re.match(r"^---+$", line.strip()):
            add_hr(doc)
            i += 1
            continue

        # 코드 블록
        if line.startswith("```"):
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            add_code_block(doc, code_lines)
            continue

        # 표
        if line.startswith("|"):
            raw_rows = []
            while i < len(lines) and lines[i].startswith("|"):
                raw_rows.append(lines[i])
                i += 1
            add_table(doc, raw_rows)
            continue

        # H1
        if re.match(r"^# [^#]", line):
            add_heading(doc, clean_inline(line[2:]), 1)
            i += 1
            continue

        # H2
        if re.match(r"^## [^#]", line):
            add_heading(doc, clean_inline(line[3:]), 2)
            i += 1
            continue

        # H3
        if re.match(r"^### [^#]", line):
            add_heading(doc, clean_inline(line[4:]), 3)
            i += 1
            continue

        # H4
        if re.match(r"^#### [^#]", line):
            add_heading(doc, clean_inline(line[5:]), 4)
            i += 1
            continue

        # 번호 목록
        if re.match(r"^\d+\. ", line):
            add_body_mixed(doc, clean_inline(line))
            i += 1
            continue

        # 점 목록
        if re.match(r"^[-*] ", line):
            add_body_mixed(doc, "  • " + clean_inline(line[2:]))
            i += 1
            continue

        # 저자 정보 (굵은 텍스트 단독 줄)
        if re.match(r"^\*\*.+\*\*$", line):
            para = doc.add_paragraph()
            run  = para.add_run(re.sub(r"\*\*(.+)\*\*", r"\1", line))
            set_run_font(run, 11, bold=True)
            set_para_format(para, 200, align=WD_ALIGN_PARAGRAPH.CENTER)
            i += 1
            continue

        # 일반 본문 (**굵게** 인라인 포함)
        if "**" in line:
            add_body_mixed(doc, clean_inline(line))
        else:
            add_body(doc, clean_inline(line))
        i += 1

    doc.save(out_path)
    print(f"[완료] {out_path}")


if __name__ == "__main__":
    convert(MD_PATH, OUT_PATH)
