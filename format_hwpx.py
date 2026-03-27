"""
논문_초안1.hwpx 학술 논문 서식 적용
폰트: 바탕/Times New Roman | 본문: 10pt 줄간격180%
제목: 16pt | 섹션: 13pt | 소섹션: 11pt
"""
import win32com.client, os, time

# ── 경로 탐색 ──────────────────────────────────────────────────
base = os.path.join(os.path.expanduser('~'), 'Desktop')
for f in os.listdir(base):
    if f.startswith('3-1'):
        CAP = os.path.join(base, f); break

for d in os.listdir(CAP):
    full = os.path.join(CAP, d)
    if os.path.isdir(full):
        for ff in os.listdir(full):
            if ff == '논문_초안1.hwpx':
                HWPX = os.path.join(full, ff)
                OUT  = os.path.join(full, '논문_최종양식.hwpx')

print(f"입력: {HWPX}\n출력: {OUT}")

# ── COM 초기화 ─────────────────────────────────────────────────
hwp = win32com.client.Dispatch("HWPFrame.HwpObject")
hwp.RegisterModule("FilePathCheckDLL", "FilePathCheckerModule")
hwp.XHwpWindows.Item(0).Visible = False
hwp.Open(HWPX, "HWPX", "forceopen:true")
time.sleep(0.5)

# ── 서식 헬퍼 ─────────────────────────────────────────────────
def char_shape(size_pt, bold=False,
               hangul="바탕", latin="Times New Roman"):
    act = hwp.CreateAction("CharShape")
    ps  = act.CreateSet(); act.GetDefault(ps)
    ps.SetItem("Height",         int(size_pt * 100))
    ps.SetItem("Bold",           bold)
    ps.SetItem("FaceNameHangul", hangul)
    ps.SetItem("FaceNameLatin",  latin)
    ps.SetItem("FaceNameOther",  latin)
    act.Execute(ps)

def para_spacing(line_pct=180, before=0, after=2, align=0):
    """align: 0=양쪽 1=왼쪽 2=오른쪽 3=가운데"""
    act = hwp.CreateAction("ParagraphShape")
    ps  = act.CreateSet(); act.GetDefault(ps)
    ps.SetItem("LineSpacingType",    2)      # 2=배수
    ps.SetItem("LineSpacing",        line_pct)
    ps.SetItem("ParaSpacingBefore",  int(before * 100))
    ps.SetItem("ParaSpacingAfter",   int(after  * 100))
    ps.SetItem("Alignment",          align)
    act.Execute(ps)

def find_and_format(keyword, size_pt, bold=True, align=1,
                    before=6, after=3, line=200):
    """keyword가 포함된 문단을 찾아 서식 적용"""
    hwp.Run("MoveDocBegin")
    pset = hwp.HParameterSet.HFindReplace
    hwp.HAction.GetDefault("RepeatFind", pset)
    pset.FindString = keyword
    pset.IgnoreCase = 1
    pset.WholeWord  = 0
    pset.RegExp     = 0
    pset.FindType   = 1
    found = hwp.HAction.Execute("RepeatFind", pset)
    if found:
        hwp.Run("MoveParaBegin")
        hwp.Run("MoveParaEndSel")
        char_shape(size_pt, bold)
        para_spacing(line, before, after, align)
    return bool(found)

# ── 1단계: 전체 기본 서식 (바탕 10pt, 줄간격 180%) ────────────
print("\n[1] 전체 기본 서식...")
hwp.Run("SelectAll")
char_shape(10, bold=False)
para_spacing(180, before=0, after=2, align=0)

# ── 2단계: 논문 제목 (16pt bold, 가운데) ──────────────────────
print("[2] 제목 서식...")
find_and_format("한국어 Direct Prompt", 16, bold=True, align=3,
                before=0, after=6, line=220)

# 저자명
find_and_format("이수현", 12, bold=True, align=3, before=4, after=2, line=200)

# 소속·이메일
find_and_format("인제대학교 의료IT", 10, bold=False, align=3,
                before=2, after=10, line=160)

# ── 3단계: H2 섹션 제목 (13pt bold, 왼쪽) ─────────────────────
print("[3] 섹션 제목 서식...")
h2_keys = [
    "초록 (Abstract)",
    "1. 서론",
    "2. 관련 연구",
    "3. 공격 유형 분류",
    "4. 데이터셋 구축",
    "5. 제안 방법",
    "6. 실험 및 결과",
    "7. 결론",
    "참고문헌 (References)",
    "부록 A.",
    "부록 B.",
]
for k in h2_keys:
    r = find_and_format(k[:8], 13, bold=True, align=1,
                        before=12, after=4, line=200)
    print(f"  {k[:14]}: {'OK' if r else '--'}")

# ── 4단계: H3 소제목 (11pt bold, 왼쪽) ───────────────────────
print("[4] 소제목 서식...")
h3_keys = [
    "2.1 Prompt Injection 공격",
    "2.2 한국어 LLM",
    "2.3 다국어 사전",
    "3.1 공격 의도",
    "3.2 한국어 언어변이",
    "3.3 2축 분류",
    "4.1 원천 데이터셋",
    "4.2 중복 제거",
    "4.3 한국어 데이터 구축",
    "5.1 전체 구조",
    "5.2 Stage 1",
    "5.3 Stage 2",
    "6.1 평가 지표",
    "6.2 베이스라인",
    "6.3 주요 결과",
    "6.4 Ablation",
    "6.5 Hard Negative",
    "6.6 캐스케이드",
]
for k in h3_keys:
    r = find_and_format(k[:10], 11, bold=True, align=1,
                        before=8, after=2, line=180)
    print(f"  {k[:16]}: {'OK' if r else '--'}")

# ── 5단계: 키워드 줄 (9pt) ────────────────────────────────────
find_and_format("키워드:", 9, bold=False, align=1,
                before=6, after=10, line=160)

# ── 6단계: 저장 ───────────────────────────────────────────────
print(f"\n[5] 저장: {OUT}")
saved = hwp.Save(False)
print(f"Save(): {saved}")

if not saved:
    pset2 = hwp.HParameterSet.HFileSaveAs
    pset2.SaveFileName = OUT
    pset2.SaveFormat   = "HWPX"
    ok = hwp.HAction.Execute("FileSaveAs", pset2)
    print(f"FileSaveAs(): {ok}")

hwp.Quit()
print("완료!")
