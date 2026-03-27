"""
논문_초안1.hwpx → 논문_최종양식.hwpx
XML 직접 수정:
  - 폰트: hangul 0(맑은고딕)→1(바탕), latin 0(바탕)→3(Cambria)
  - 줄간격: charPr·paraPr ID 7-14, 20-33 모두 115→180%
  - 제목·섹션 높이는 유지 (docx에서 이미 설정됨)
  - 단락 앞뒤 간격도 논문 기준으로 조정
"""
import zipfile, shutil, os, re, sys

# ── 경로 ────────────────────────────────────────────────────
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
                OUT  = os.path.join(full, '논문_초안1.hwpx')

print(f"입력: {HWPX}")
shutil.copy2(HWPX, OUT)

# ── ZIP에서 파일 읽기 ─────────────────────────────────────
with zipfile.ZipFile(OUT, 'r') as z:
    all_files = {name: z.read(name) for name in z.namelist()}

header_xml  = all_files['Contents/header.xml'].decode('utf-8')
section_xml = all_files['Contents/section0.xml'].decode('utf-8')

# ════════════════════════════════════════════════════════════
# 1. header.xml 수정
# ════════════════════════════════════════════════════════════
h = header_xml

# ── 1-A. LATIN fontface에 Times New Roman 추가 ─────────────
# 현재 LATIN fontCnt="4" → 5로 늘리고 id=4 추가
h = h.replace(
    '<hh:fontface lang="LATIN" fontCnt="4">',
    '<hh:fontface lang="LATIN" fontCnt="5">'
)
# Cambria 다음에 Times New Roman 삽입
times_entry = ('<hh:font id="4" face="Times New Roman" type="TTF" isEmbedded="0">'
               '<hh:typeInfo familyType="FCAT_GOTHIC" weight="5" proportion="3" '
               'contrast="5" strokeVariation="4" armStyle="6" letterform="3" '
               'midline="2" xHeight="4"/></hh:font>')
h = h.replace(
    '</hh:fontface><hh:fontface lang="HANJA"',
    times_entry + '</hh:fontface><hh:fontface lang="HANJA"',
    1  # 첫 번째 LATIN fontface만
)

# ── 1-B. charPr 수정: ID 7~14 ────────────────────────────
def patch_charpr(xml, cid, new_hangul='1', new_latin='4'):
    """charPr id=cid 의 fontRef hangul/latin 값 변경"""
    def replacer(m):
        block = m.group(0)
        block = re.sub(r'(hangul=")[^"]*(")', rf'\g<1>{new_hangul}\2', block)
        block = re.sub(r'(latin=")[^"]*(")',  rf'\g<1>{new_latin}\2',  block, count=1)
        return block
    pattern = rf'<hh:charPr id="{cid}".*?</hh:charPr>'
    return re.sub(pattern, replacer, xml, flags=re.DOTALL)

for cid in range(7, 15):
    h = patch_charpr(h, cid, new_hangul='1', new_latin='4')
    print(f"  charPr {cid}: font → 바탕/Times New Roman")

# ── 1-C. paraPr 수정: ID 20~33 줄간격 115→180 ────────────
def patch_parapr_spacing(xml, pid, new_value='180'):
    """paraPr id=pid 의 lineSpacing value 변경"""
    # switch/case 안 두 군데 모두 변경
    def replacer(m):
        block = m.group(0)
        block = re.sub(
            r'(<hh:lineSpacing type="PERCENT" value=")[^"]*(")',
            rf'\g<1>{new_value}\2',
            block
        )
        return block
    pattern = rf'<hh:paraPr id="{pid}".*?</hh:paraPr>'
    return re.sub(pattern, replacer, xml, flags=re.DOTALL)

# paraPr 정의별 줄간격 및 정렬 전략
# ID 20: 논문 제목 문단 (가운데, 줄간격 200%)
# ID 21: 저자명 (가운데, 200%)
# ID 22: 소속 (가운데, 160%)
# ID 23-24: H2 섹션 제목 (왼쪽, 200%)
# ID 25-33: 본문·기타 (왼쪽, 180%)

spacing_map = {
    20: '200', 21: '200', 22: '160',   # 제목/저자/소속
    23: '200', 24: '200',               # H2 제목
    25: '180', 26: '180', 27: '180',    # 본문
    28: '180', 29: '180', 30: '180',
    31: '160', 32: '180', 33: '180',
}

for pid, val in spacing_map.items():
    h = patch_parapr_spacing(h, pid, val)
    print(f"  paraPr {pid}: lineSpacing → {val}%")

# ── 1-D. 문단 앞뒤 간격 (prev/next) 수정 ─────────────────
# paraPr 20 (논문 제목): prev=0, next=2000
def patch_margin(xml, pid, prev=None, next_val=None):
    """paraPr id=pid 의 prev/next margin 변경 (두 케이스 모두)"""
    def replacer(m):
        block = m.group(0)
        if prev is not None:
            block = re.sub(r'(<hc:prev value=")[^"]*(")', rf'\g<1>{prev}\2', block)
        if next_val is not None:
            block = re.sub(r'(<hc:next value=")[^"]*(")', rf'\g<1>{next_val}\2', block)
        return block
    pattern = rf'<hh:paraPr id="{pid}".*?</hh:paraPr>'
    return re.sub(pattern, replacer, xml, flags=re.DOTALL)

# 제목 문단: 앞 0, 뒤 넉넉하게
h = patch_margin(h, 20, prev='0',    next_val='2000')
h = patch_margin(h, 21, prev='1000', next_val='500')   # 저자명
h = patch_margin(h, 22, prev='500',  next_val='2500')  # 소속
h = patch_margin(h, 23, prev='0',    next_val='800')   # 구분선
h = patch_margin(h, 24, prev='2000', next_val='800')   # H2 제목 앞뒤
h = patch_margin(h, 25, prev='0',    next_val='400')   # 본문

# ════════════════════════════════════════════════════════════
# 2. section0.xml 수정 (여백 조정: A4 논문 기준)
# ════════════════════════════════════════════════════════════
s = section_xml

# 기존 여백: left=8504, right=8504, top=5668, bottom=4252
# 논문 기준: top=8504(30mm), bottom=7087(25mm), left=8504(30mm), right=8504(30mm)
s = re.sub(
    r'(<hp:margin header=")[^"]*(" footer=")[^"]*(" gutter=")[^"]*(" left=")[^"]*(" right=")[^"]*(" top=")[^"]*(" bottom=")[^"]*(")',
    r'\g<1>4252\g<2>4252\g<3>0\g<4>8504\g<5>7087\g<6>8504\g<7>8504\g<8>',
    s
)
print("\n  페이지 여백 조정 완료")

# ════════════════════════════════════════════════════════════
# 3. 수정된 XML로 새 HWPX 저장
# ════════════════════════════════════════════════════════════
all_files['Contents/header.xml']  = h.encode('utf-8')
all_files['Contents/section0.xml'] = s.encode('utf-8')

import os as _os
tmp = OUT + '.tmp'
with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
    # mimetype은 압축 없이 첫 번째로
    zout.writestr(zipfile.ZipInfo('mimetype'), all_files['mimetype'])
    for name, data in all_files.items():
        if name == 'mimetype':
            continue
        zout.writestr(name, data)

_os.replace(tmp, OUT)
print(f"\n[완료] {OUT}")
print("→ 한글 2022에서 열어 확인하세요!")
