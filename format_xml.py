"""
HWPX XML 직접 수정 - 학술 논문 서식 적용
- 헤더에서 스타일 정의 확인 후 수정
- 섹션에서 각 문단에 서식 적용
"""
import zipfile, shutil, os, re
from lxml import etree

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

print(f"입력: {HWPX}")
shutil.copy2(HWPX, OUT)
print(f"복사: {OUT}")

# ── XML 네임스페이스 ───────────────────────────────────────────
NS = {
    'hh': 'http://www.hancom.co.kr/hwpml/2012/head',
    'hp': 'http://www.hancom.co.kr/hwpml/2012/paragraph',
}

def ns(prefix, tag):
    return f"{{{NS[prefix]}}}{tag}"

# ── HWPX 읽기 ─────────────────────────────────────────────────
with zipfile.ZipFile(OUT, 'r') as z:
    header_xml  = z.read('Contents/header.xml')
    section_xml = z.read('Contents/section0.xml')
    all_files   = {n: z.read(n) for n in z.namelist()}

header  = etree.fromstring(header_xml)
section = etree.fromstring(section_xml)

# ── 헤더 분석 ─────────────────────────────────────────────────
print("\n=== 기존 charPr 목록 ===")
charPrs = header.findall('.//hh:charPr', NS)
for cp in charPrs:
    cid = cp.get('id')
    fonts = cp.findall('.//hh:fontRef', NS)
    sz    = cp.find('.//hh:sz', NS)
    print(f"  id={cid} sz={sz.get('val') if sz is not None else 'N/A'} fonts={[f.get('hangul') for f in fonts]}")

print("\n=== 기존 paraPr 목록 ===")
paraPrs = header.findall('.//hh:paraPr', NS)
for pp in paraPrs:
    pid = pp.get('id')
    ls  = pp.find('.//hh:lineSpacing', NS)
    print(f"  id={pid} lineSpacing={ls.attrib if ls is not None else 'N/A'}")
