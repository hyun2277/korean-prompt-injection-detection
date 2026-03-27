"""
논문_초안_더미.md → 한글(.hwp) 변환 스크립트
Hangul 2022 COM 자동화 사용
"""
import win32com.client
import re
import os
import sys

MD_PATH = r"C:\Users\sh050\Desktop\3-1 캡스톤\논문\논문_초안_더미.md"
HWP_PATH = r"C:\Users\sh050\Desktop\3-1 캡스톤\논문\논문_초안.hwp"


def insert_text(hwp, text):
    act = hwp.CreateAction("InsertText")
    pset = act.CreateSet()
    act.GetDefault(pset)
    pset.SetItem("Text", text)
    act.Execute(pset)


def new_para(hwp):
    hwp.HAction.Run("BreakPara")


def apply_char_shape(hwp, size=10, bold=False, color=0x000000):
    """글자 모양 설정 (size: pt 단위 × 100)"""
    act = hwp.CreateAction("CharShape")
    pset = act.CreateSet()
    act.GetDefault(pset)
    pset.SetItem("Height", size * 100)
    pset.SetItem("Bold", bold)
    pset.SetItem("TextColor", color)
    act.Execute(pset)


def apply_para_align(hwp, align=0):
    """문단 정렬: 0=왼쪽, 1=가운데, 2=오른쪽, 3=양쪽"""
    act = hwp.CreateAction("ParagraphShape")
    pset = act.CreateSet()
    act.GetDefault(pset)
    pset.SetItem("Alignment", align)
    act.Execute(pset)


def insert_heading(hwp, text, level):
    """제목 삽입 (level 1~3)"""
    sizes = {1: 18, 2: 14, 3: 12}
    size = sizes.get(level, 11)
    apply_char_shape(hwp, size=size, bold=True)
    apply_para_align(hwp, 0)
    insert_text(hwp, text)
    new_para(hwp)
    apply_char_shape(hwp, size=10, bold=False)


def insert_body(hwp, text):
    """본문 텍스트 삽입"""
    apply_char_shape(hwp, size=10, bold=False)
    if text.strip():
        insert_text(hwp, text)
    new_para(hwp)


def insert_bold_body(hwp, text):
    """굵은 본문"""
    apply_char_shape(hwp, size=10, bold=True)
    insert_text(hwp, text)
    apply_char_shape(hwp, size=10, bold=False)
    new_para(hwp)


def insert_horizontal_rule(hwp):
    """구분선 (─ 반복)"""
    apply_char_shape(hwp, size=8, bold=False, color=0x888888)
    insert_text(hwp, "─" * 50)
    new_para(hwp)
    apply_char_shape(hwp, size=10, bold=False, color=0x000000)


def parse_table_row(row):
    """마크다운 표 행 → 셀 리스트"""
    cells = [c.strip() for c in row.strip().strip('|').split('|')]
    return cells


def create_table(hwp, table_rows):
    """마크다운 표 → HWP 표 생성"""
    if not table_rows:
        return

    # 구분선 행 제거
    data_rows = [r for r in table_rows if not re.match(r'^\|[-|: ]+\|$', r)]
    if not data_rows:
        return

    row_count = len(data_rows)
    col_count = len(parse_table_row(data_rows[0]))

    # 표 생성 액션
    act = hwp.CreateAction("TableCreate")
    pset = act.CreateSet()
    act.GetDefault(pset)
    pset.SetItem("Rows", row_count)
    pset.SetItem("Cols", col_count)
    pset.SetItem("WidthType", 0)  # 0=단에 맞춤
    pset.SetItem("HeightType", 1)  # 1=자동
    act.Execute(pset)

    # 각 셀에 내용 입력
    for r_idx, row in enumerate(data_rows):
        cells = parse_table_row(row)
        for c_idx, cell_text in enumerate(cells):
            hwp.SetPos(hwp.GetPos()[0], r_idx * col_count + c_idx, 0)
            # 첫 번째 행은 헤더 → 굵게
            if r_idx == 0:
                apply_char_shape(hwp, size=9, bold=True)
            else:
                apply_char_shape(hwp, size=9, bold=False)
            # **굵게** 처리
            clean = re.sub(r'\*\*(.+?)\*\*', r'\1', cell_text)
            insert_text(hwp, clean)

    # 표 밖으로 이동
    hwp.HAction.Run("MoveTableOut")
    new_para(hwp)
    apply_char_shape(hwp, size=10, bold=False)


def process_inline(text):
    """인라인 마크다운 제거 (굵게, 이탤릭, 코드 등)"""
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    text = re.sub(r'`(.+?)`', r'\1', text)
    return text


def convert(md_path, hwp_path):
    # Hangul COM 초기화
    try:
        hwp = win32com.client.Dispatch("HWPFrame.HwpObject")
    except Exception as e:
        print(f"[오류] 한글 COM 초기화 실패: {e}")
        print("한글 2022가 제대로 설치되어 있는지 확인하세요.")
        sys.exit(1)

    hwp.RegisterModule("FilePathCheckDLL", "FilePathCheckerModule")
    hwp.XHwpWindows.Item(0).Visible = False  # 백그라운드 실행
    hwp.NewFile()

    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()

    lines = content.split('\n')
    i = 0

    # 용지 설정 (A4)
    hwp.HAction.Run("PageSetup")

    while i < len(lines):
        line = lines[i]

        # 빈 줄
        if line.strip() == '':
            i += 1
            continue

        # 구분선
        if re.match(r'^---+$', line.strip()):
            insert_horizontal_rule(hwp)
            i += 1
            continue

        # > 인용구 (작성 가이드) → 건너뜀
        if line.startswith('>'):
            i += 1
            continue

        # 코드 블록
        if line.startswith('```'):
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].startswith('```'):
                code_lines.append(lines[i])
                i += 1
            i += 1  # 닫는 ```
            apply_char_shape(hwp, size=9, bold=False, color=0x444444)
            for cl in code_lines:
                insert_text(hwp, cl if cl else ' ')
                new_para(hwp)
            apply_char_shape(hwp, size=10, bold=False, color=0x000000)
            new_para(hwp)
            continue

        # 표 시작
        if line.startswith('|'):
            table_lines = []
            while i < len(lines) and lines[i].startswith('|'):
                table_lines.append(lines[i])
                i += 1
            create_table(hwp, table_lines)
            continue

        # 제목 H1
        if re.match(r'^# [^#]', line):
            insert_heading(hwp, process_inline(line[2:]), 1)
            i += 1
            continue

        # 제목 H2
        if re.match(r'^## [^#]', line):
            insert_heading(hwp, process_inline(line[3:]), 2)
            i += 1
            continue

        # 제목 H3
        if re.match(r'^### [^#]', line):
            insert_heading(hwp, process_inline(line[4:]), 3)
            i += 1
            continue

        # 제목 H4
        if re.match(r'^#### [^#]', line):
            apply_char_shape(hwp, size=10, bold=True)
            insert_text(hwp, process_inline(line[5:]))
            apply_char_shape(hwp, size=10, bold=False)
            new_para(hwp)
            i += 1
            continue

        # 목록 (번호)
        if re.match(r'^\d+\. ', line):
            insert_body(hwp, process_inline(line))
            i += 1
            continue

        # 목록 (점)
        if re.match(r'^[-*] ', line):
            insert_body(hwp, '  • ' + process_inline(line[2:]))
            i += 1
            continue

        # 저자 정보 라인 (이름, 소속, 이메일)
        if re.match(r'^\*\*.+\*\*$', line):
            insert_bold_body(hwp, re.sub(r'\*\*(.+)\*\*', r'\1', line))
            i += 1
            continue

        # 일반 본문
        insert_body(hwp, process_inline(line))
        i += 1

    # 저장
    hwp.SaveAs(hwp_path, "HWP")
    hwp.Quit()
    print(f"[완료] 저장됨: {hwp_path}")


if __name__ == "__main__":
    convert(MD_PATH, HWP_PATH)
