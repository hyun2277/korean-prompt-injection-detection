"""헤더 XML 전체 분석"""
import zipfile, os, sys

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

with zipfile.ZipFile(HWPX, 'r') as z:
    header_raw  = z.read('Contents/header.xml')
    section_raw = z.read('Contents/section0.xml')

# 헤더에서 charPrList, paraPrList, styleList 출력
import re

charPr_section = re.search(r'<hh:charPrList[^>]*>(.*?)</hh:charPrList>',
                           header_raw.decode('utf-8'), re.DOTALL)
paraPr_section = re.search(r'<hh:paraPrList[^>]*>(.*?)</hh:paraPrList>',
                           header_raw.decode('utf-8'), re.DOTALL)
style_section  = re.search(r'<hh:styleList[^>]*>(.*?)</hh:styleList>',
                           header_raw.decode('utf-8'), re.DOTALL)

print("=== charPrList ===")
if charPr_section:
    sys.stdout.buffer.write(charPr_section.group(0)[:5000].encode('utf-8', errors='replace'))
else:
    print("Not found")

print("\n\n=== paraPrList ===")
if paraPr_section:
    sys.stdout.buffer.write(paraPr_section.group(0)[:5000].encode('utf-8', errors='replace'))
else:
    print("Not found")

print("\n\n=== styleList ===")
if style_section:
    sys.stdout.buffer.write(style_section.group(0)[:3000].encode('utf-8', errors='replace'))
else:
    print("Not found")

# 섹션에서 사용된 고유 charPrIDRef/paraPrIDRef 수집
print("\n\n=== 섹션에서 사용된 ID ===")
char_ids = set(re.findall(r'charPrIDRef="(\d+)"', section_raw.decode('utf-8')))
para_ids = set(re.findall(r'paraPrIDRef="(\d+)"', section_raw.decode('utf-8')))
print(f"charPrIDRef: {sorted(int(x) for x in char_ids)}")
print(f"paraPrIDRef: {sorted(int(x) for x in para_ids)}")
