"""
STEP 1-3: 영어 → 한국어 번역
- 공격 샘플 전체 + 정상 샘플 3,500개 번역
- 중단/재시작 가능 (체크포인트 저장)
- rate limit 처리 (1초 간격)
"""

import pandas as pd
import time
import os
from deep_translator import GoogleTranslator
from tqdm import tqdm

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
INPUT_PATH  = os.path.join(DATA_DIR, 'en_unified.csv')
OUTPUT_PATH = os.path.join(DATA_DIR, 'ko_translated.csv')

BENIGN_LIMIT = 3500   # 정상 샘플 번역 수
DELAY        = 1.0    # 요청 간격 (초)
MAX_CHARS    = 4500   # Google Translate 최대 글자 수

translator = GoogleTranslator(source='en', target='ko')

def translate_text(text):
    if not isinstance(text, str) or text.strip() == '':
        return ''
    text = text[:MAX_CHARS]
    try:
        result = translator.translate(text)
        return result if result else ''
    except Exception as e:
        print(f"\n[번역 오류] {e}")
        time.sleep(5)
        try:
            return translator.translate(text)
        except:
            return ''

# ── 데이터 로드 ───────────────────────────────────────────────────
df = pd.read_csv(INPUT_PATH)

attacks = df[df['label'] == 1].reset_index(drop=True)
benign  = df[df['label'] == 0].sample(n=BENIGN_LIMIT, random_state=42).reset_index(drop=True)
to_translate = pd.concat([attacks, benign], ignore_index=True)

print(f"번역 대상: 공격 {len(attacks)}개 + 정상 {len(benign)}개 = {len(to_translate)}개")

# ── 체크포인트: 이미 번역된 것 건너뛰기 ──────────────────────────
if os.path.exists(OUTPUT_PATH):
    done = pd.read_csv(OUTPUT_PATH)
    done_texts = set(done['text_en'].tolist())
    print(f"이미 번역됨: {len(done)}개, 남은 것: {len(to_translate) - len(done_texts)}개")
else:
    done = pd.DataFrame()
    done_texts = set()

# ── 번역 실행 ─────────────────────────────────────────────────────
results = []
for _, row in tqdm(to_translate.iterrows(), total=len(to_translate), desc='번역 중'):
    text_en = str(row['text'])
    if text_en in done_texts:
        continue

    text_ko = translate_text(text_en)
    results.append({
        'text_en':     text_en,
        'text_ko':     text_ko,
        'label':       row['label'],
        'attack_type': row['attack_type'],
        'source':      row['source'],
    })
    time.sleep(DELAY)

    # 100개마다 중간 저장
    if len(results) % 100 == 0:
        tmp = pd.concat([done, pd.DataFrame(results)], ignore_index=True)
        tmp.to_csv(OUTPUT_PATH, index=False, encoding='utf-8-sig')

# ── 최종 저장 ─────────────────────────────────────────────────────
final = pd.concat([done, pd.DataFrame(results)], ignore_index=True)
final.to_csv(OUTPUT_PATH, index=False, encoding='utf-8-sig')
print(f"\n번역 완료: {OUTPUT_PATH}")
print(f"전체: {len(final)}행")
