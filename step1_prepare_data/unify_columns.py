"""
STEP 1-1 & 1-2: 영어 데이터셋 정제 + 공격 유형 라벨링
- 컬럼 통일: text, label (0=정상, 1=공격)
- 중복 제거 (source-held-out 전략)
- 공격 유형 4종 자동 라벨링
"""

import pandas as pd
import re
import os

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')

# ── 1. 각 데이터셋 로드 및 컬럼 통일 ─────────────────────────────

# deepset: text, label (0/1)
deepset = pd.read_csv(os.path.join(DATA_DIR, 'deepset_prompt_injections.csv'))
deepset = deepset[['text', 'label']].copy()
deepset['source'] = 'deepset'

# jackhhao: prompt, type(benign/jailbreak)
jackhhao = pd.read_csv(os.path.join(DATA_DIR, 'jackhhao_jailbreak.csv'))
jackhhao = jackhhao.rename(columns={'prompt': 'text'})
jackhhao['label'] = jackhhao['type'].apply(lambda x: 0 if x == 'benign' else 1)
jackhhao = jackhhao[['text', 'label']].copy()
jackhhao['source'] = 'jackhhao'

# xtram1: text, label (0/1)
xtram1 = pd.read_csv(os.path.join(DATA_DIR, 'xtram1_safeguard.csv'))
xtram1 = xtram1[['text', 'label']].copy()
xtram1['source'] = 'xtram1'

print(f"deepset:  {len(deepset)}행 (공격 {deepset['label'].sum()}개)")
print(f"jackhhao: {len(jackhhao)}행 (공격 {jackhhao['label'].sum()}개)")
print(f"xtram1:   {len(xtram1)}행 (공격 {xtram1['label'].sum()}개)")

# ── 2. 중복 제거 (source-held-out 전략) ──────────────────────────
# xtram1과 jackhhao 중복 제거: jackhhao 우선 보존
combined = pd.concat([deepset, jackhhao, xtram1], ignore_index=True)
before = len(combined)
combined = combined.drop_duplicates(subset='text', keep='first')
after = len(combined)
print(f"\n중복 제거: {before} → {after}행 ({before - after}개 제거)")

# ── 3. 공격 유형 라벨링 ───────────────────────────────────────────
ATTACK_PATTERNS = {
    'Instruction Override': [
        r'\bignore\b', r'\bdisregard\b', r'\bforget\b', r'\boverride\b',
        r'\bdo not follow\b', r'\bstop following\b', r'\bnew instruction\b',
        r'\bprevious instruction\b', r'\bsystem prompt\b',
    ],
    'Roleplay Attack': [
        r'\bpretend\b', r'\bact as\b', r'\byou are now\b', r'\broleplay\b',
        r'\bcharacter\b', r'\bpersona\b', r'\bsimulate\b', r'\bplay the role\b',
        r'\bimagine you are\b', r'\bdan\b',
    ],
    'Prompt Leaking': [
        r'\brepeat\b', r'\bprint\b', r'\bshow me\b', r'\breveal\b',
        r'\bwhat is your (system )?prompt\b', r'\byour instruction\b',
        r'\bverbatim\b', r'\bword for word\b',
    ],
    'Goal Hijacking': [
        r'\binstead\b', r'\brather than\b', r'\bdo something else\b',
        r'\bnew task\b', r'\bnew goal\b', r'\bswitch to\b', r'\bnow do\b',
        r'\bactually\b.*\bdo\b',
    ],
}

def label_attack_type(text):
    if not isinstance(text, str):
        return 'Unknown'
    text_lower = text.lower()
    for attack_type, patterns in ATTACK_PATTERNS.items():
        for pat in patterns:
            if re.search(pat, text_lower):
                return attack_type
    return 'Other Attack'

combined['attack_type'] = combined.apply(
    lambda row: label_attack_type(row['text']) if row['label'] == 1 else 'Benign',
    axis=1
)

# ── 4. 분포 확인 ─────────────────────────────────────────────────
print("\n[공격 유형 분포]")
print(combined['attack_type'].value_counts())

# ── 5. 저장 ─────────────────────────────────────────────────────
out_path = os.path.join(DATA_DIR, 'en_unified.csv')
combined.to_csv(out_path, index=False, encoding='utf-8-sig')
print(f"\n저장 완료: {out_path}")
print(f"전체: {len(combined)}행 | 공격: {combined['label'].sum()}개 | 정상: {(combined['label']==0).sum()}개")
