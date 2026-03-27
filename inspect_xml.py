"""HWPX 구조 상세 분석"""
import zipfile, os
from lxml import etree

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

# 헤더 전체 출력 (처음 3000자)
import sys
sys.stdout.buffer.write(b"=== HEADER (first 3000) ===\n")
sys.stdout.buffer.write(header_raw[:3000])
sys.stdout.buffer.write(b"\n\n")

# 섹션 처음 5000자
sys.stdout.buffer.write(b"=== SECTION (first 5000) ===\n")
sys.stdout.buffer.write(section_raw[:5000])
