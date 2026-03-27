"""
STEP 1-5: 데이터셋 분할
- 번역 데이터 + 합성 데이터 합쳐서 분할
- Train / Val / Test = 8:1:1
- 합성 데이터는 Train에만 포함
"""

import pandas as pd
import os
from sklearn.model_selection import train_test_split

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')

# ── 번역 데이터 로드 ───────────────────────────────────────────────
translated = pd.read_csv(os.path.join(DATA_DIR, 'ko_translated.csv'))
translated = translated[translated['text_ko'].notna() & (translated['text_ko'].str.strip() != '')].reset_index(drop=True)
translated = translated[['text_ko', 'label', 'attack_type']].rename(columns={'text_ko': 'text'})
print(f"번역 데이터: {len(translated)}행 (공격 {translated['label'].sum()} / 정상 {(translated['label']==0).sum()})")

# ── 합성 데이터 로드 ───────────────────────────────────────────────
synthetic = pd.read_csv(os.path.join(DATA_DIR, 'ko_synthetic.csv'))
synthetic = synthetic[['text', 'label', 'attack_type']]
print(f"합성 데이터: {len(synthetic)}행 (공격 {synthetic['label'].sum()}개)")

# ── 번역 데이터 분할 (8:1:1) ──────────────────────────────────────
train_t, tmp = train_test_split(translated, test_size=0.2, random_state=42, stratify=translated['label'])
val, test = train_test_split(tmp, test_size=0.5, random_state=42, stratify=tmp['label'])

# ── 합성 데이터는 Train에만 추가 ──────────────────────────────────
train = pd.concat([train_t, synthetic], ignore_index=True)

print(f"\nTrain: {len(train)} (번역 {len(train_t)} + 합성 {len(synthetic)})")
print(f"Val:   {len(val)}")
print(f"Test:  {len(test)}")

print("\n[Train 공격 유형 분포]")
print(train['attack_type'].value_counts())

# ── 저장 ─────────────────────────────────────────────────────────
for split_name, split_df in [('train', train), ('val', val), ('test', test)]:
    path = os.path.join(DATA_DIR, f'ko_{split_name}.csv')
    split_df.to_csv(path, index=False, encoding='utf-8-sig')
    print(f"저장: {path}")

print("\n데이터셋 분할 완료!")
