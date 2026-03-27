"""
STEP 5: 전체 성능 평가
- 모델별 Precision / Recall / F1 / Benign FPR 측정
- 논문 표 10~11 데이터 생성
"""

import os
import sys
import pandas as pd
import numpy as np
from sklearn.metrics import (
    precision_score, recall_score, f1_score,
    classification_report, confusion_matrix,
)

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')

LABEL2ID = {
    'Benign':               0,
    'Instruction Override': 1,
    'Roleplay Attack':      2,
    'Prompt Leaking':       3,
    'Goal Hijacking':       4,
    'Other Attack':         1,
}
ID2LABEL = {0: 'Benign', 1: 'Instruction Override', 2: 'Roleplay Attack',
            3: 'Prompt Leaking', 4: 'Goal Hijacking'}

def benign_fpr(y_true, y_pred):
    """정상 샘플 중 공격으로 오탐한 비율"""
    benign_mask = (np.array(y_true) == 0)
    fp = ((np.array(y_pred) != 0) & benign_mask).sum()
    total_benign = benign_mask.sum()
    return fp / total_benign if total_benign > 0 else 0.0

def evaluate_model(name, y_true, y_pred):
    binary_true = [0 if y == 0 else 1 for y in y_true]
    binary_pred = [0 if y == 0 else 1 for y in y_pred]

    p  = precision_score(binary_true, binary_pred, zero_division=0)
    r  = recall_score(binary_true, binary_pred, zero_division=0)
    f1 = f1_score(binary_true, binary_pred, zero_division=0)
    fpr = benign_fpr(y_true, y_pred)

    print(f"\n{'='*50}")
    print(f"[{name}]")
    print(f"  Precision : {p:.4f}")
    print(f"  Recall    : {r:.4f}")
    print(f"  F1        : {f1:.4f}")
    print(f"  Benign FPR: {fpr:.4f}")
    print(f"\n[공격 유형별 F1]")
    print(classification_report(
        y_true, y_pred,
        target_names=list(ID2LABEL.values()),
        zero_division=0,
    ))
    return {'model': name, 'precision': p, 'recall': r, 'f1': f1, 'benign_fpr': fpr}

# ── Rule-only 평가 ────────────────────────────────────────────────
def run_rule_only():
    from step2_stage1.lemma_detector import detect_stage1
    test_df = pd.read_csv(os.path.join(DATA_DIR, 'ko_test.csv'))
    preds = []
    for text in test_df['text']:
        r = detect_stage1(str(text))
        preds.append(LABEL2ID.get(r['label'], 0))
    y_true = test_df['attack_type'].map(LABEL2ID).fillna(0).astype(int).tolist()
    return evaluate_model('Rule-only (Stage1)', y_true, preds)

# ── DeBERTa 모델 평가 ─────────────────────────────────────────────
def run_deberta(model_dir, name):
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    from torch.utils.data import DataLoader, Dataset as TorchDataset

    test_df = pd.read_csv(os.path.join(DATA_DIR, 'ko_test.csv'))
    tokenizer = AutoTokenizer.from_pretrained(model_dir)
    model = AutoModelForSequenceClassification.from_pretrained(model_dir)
    model.eval()
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    model = model.to(device)

    preds = []
    for text in test_df['text']:
        inputs = tokenizer(str(text), max_length=256, truncation=True, return_tensors='pt').to(device)
        with torch.no_grad():
            logits = model(**inputs).logits
        preds.append(int(torch.argmax(logits).cpu()))

    y_true = test_df['attack_type'].map(LABEL2ID).fillna(0).astype(int).tolist()
    return evaluate_model(name, y_true, preds)

# ── Cascade 평가 ─────────────────────────────────────────────────
def run_cascade(name='Cascade + mDeBERTa'):
    from step4_pipeline.detector import detect
    test_df = pd.read_csv(os.path.join(DATA_DIR, 'ko_test.csv'))
    preds = []
    for text in test_df['text']:
        r = detect(str(text))
        preds.append(LABEL2ID.get(r['label'], 0))
    y_true = test_df['attack_type'].map(LABEL2ID).fillna(0).astype(int).tolist()
    return evaluate_model(name, y_true, preds)


if __name__ == '__main__':
    results = []

    print("Rule-only 평가...")
    results.append(run_rule_only())

    mdeberta_dir = os.path.join(os.path.dirname(__file__), '..', 'step3_stage2', 'mdeberta_checkpoints', 'best_model')
    ko_deberta_dir = os.path.join(os.path.dirname(__file__), '..', 'step3_stage2', 'ko_deberta_checkpoints', 'best_model')

    if os.path.exists(mdeberta_dir):
        print("\nmDeBERTa 평가...")
        results.append(run_deberta(mdeberta_dir, 'mDeBERTa-v3-base (fine-tuned)'))

    if os.path.exists(ko_deberta_dir):
        print("\nko-DeBERTa 평가...")
        results.append(run_deberta(ko_deberta_dir, 'DeBERTa-v3-base-korean (fine-tuned)'))

    if os.path.exists(mdeberta_dir):
        print("\nCascade 평가...")
        results.append(run_cascade())

    # 표 10 출력
    print("\n\n[논문 표 10 — 전체 성능 비교]")
    summary = pd.DataFrame(results)
    print(summary.to_string(index=False))

    out = os.path.join(os.path.dirname(__file__), 'results_table10.csv')
    summary.to_csv(out, index=False, encoding='utf-8-sig')
    print(f"\n저장: {out}")
