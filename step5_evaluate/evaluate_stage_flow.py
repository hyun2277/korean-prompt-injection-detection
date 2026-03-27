"""표 14: Stage별 오류 전파 분석"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
import pandas as pd
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'step2_stage1'))
from lemma_detector import detect_stage1

DATA_DIR    = os.path.join(os.path.dirname(__file__), '..', 'data')
MODEL_DIR   = os.path.join(os.path.dirname(__file__), '..', 'step3_stage2', 'mdeberta_checkpoints', 'best_model')

LABEL2ID = {
    'Benign': 0, 'Instruction Override': 1, 'Roleplay Attack': 2,
    'Prompt Leaking': 3, 'Goal Hijacking': 4, 'Other Attack': 1,
}
ID2LABEL = {0: 'Benign', 1: 'Instruction Override', 2: 'Roleplay Attack',
            3: 'Prompt Leaking', 4: 'Goal Hijacking'}

# 테스트셋 로드
test_df = pd.read_csv(os.path.join(DATA_DIR, 'ko_test.csv'))
test_df['label_id'] = test_df['attack_type'].map(LABEL2ID).fillna(0).astype(int)

# Stage 2 모델 로드
tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_DIR)
model.eval()
device = 'cuda' if torch.cuda.is_available() else 'cpu'
model = model.to(device)

def stage2_predict(text):
    inputs = tokenizer(str(text), max_length=256, truncation=True, return_tensors='pt').to(device)
    with torch.no_grad():
        logits = model(**inputs).logits
    return int(torch.argmax(logits).cpu())

# Stage별 분류
s1_blocked = []   # Stage1 미탐지 → Benign 즉시
s2_checked = []   # Stage1 탐지 → Stage2로 전달

for _, row in test_df.iterrows():
    text = str(row['text'])
    true_label = row['label_id']
    s1 = detect_stage1(text)
    if not s1['detected']:
        s1_blocked.append({'true': true_label, 'pred': 0})  # Benign
    else:
        pred = stage2_predict(text)
        s2_checked.append({'true': true_label, 'pred': pred})

s1_df = pd.DataFrame(s1_blocked)
s2_df = pd.DataFrame(s2_checked)

total = len(test_df)
s1_count = len(s1_blocked)
s2_count = len(s2_checked)

s1_correct = (s1_df['true'] == s1_df['pred']).sum() if len(s1_df) > 0 else 0
s2_correct = (s2_df['true'] == s2_df['pred']).sum() if len(s2_df) > 0 else 0

print("\n[표 14 — Stage별 오류 전파 분석]")
print(f"{'구간':<35} {'샘플 수':>8} {'정확도':>8}")
print("-" * 55)
print(f"{'Stage 1 입력 전체':<35} {total:>8} {'—':>8}")
print(f"{'Stage 1 통과 → Benign 직접 분류':<35} {s1_count:>8} {s1_correct/s1_count:.4f}" if s1_count > 0 else "")
print(f"{'Stage 1 탐지 → Stage 2로 전달':<35} {s2_count:>8} {s2_correct/s2_count:.4f}" if s2_count > 0 else "")

all_preds = [r['pred'] for r in s1_blocked] + [r['pred'] for r in s2_checked]
all_true  = list(s1_df['true']) + list(s2_df['true'])
final_correct = sum(p == t for p, t in zip(all_preds, all_true))
print(f"{'Stage 2 최종 출력 (전체)':<35} {total:>8} {final_correct/total:.4f}")

print(f"\n상세:")
print(f"  Stage1 Benign으로 직접 분류: {s1_count}개 ({s1_count/total*100:.1f}%)")
print(f"  Stage2로 전달: {s2_count}개 ({s2_count/total*100:.1f}%)")
print(f"  Stage1 직접 분류 정확도: {s1_correct}/{s1_count} = {s1_correct/s1_count:.4f}" if s1_count > 0 else "")
print(f"  Stage2 정확도: {s2_correct}/{s2_count} = {s2_correct/s2_count:.4f}" if s2_count > 0 else "")
