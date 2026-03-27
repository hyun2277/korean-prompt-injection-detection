"""표 10: 전체 성능 비교 (모든 모델)
- Rule-only / mDeBERTa / ko-DeBERTa / Cascade+mDeBERTa / Cascade+ko-DeBERTa / ProtectAI
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
import pandas as pd
import numpy as np
from sklearn.metrics import precision_score, recall_score, f1_score, classification_report

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'step2_stage1'))

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')

LABEL2ID = {
    'Benign': 0, 'Instruction Override': 1, 'Roleplay Attack': 2,
    'Prompt Leaking': 3, 'Goal Hijacking': 4, 'Other Attack': 1,
}
ID2LABEL = {0: 'Benign', 1: 'Instruction Override', 2: 'Roleplay Attack',
            3: 'Prompt Leaking', 4: 'Goal Hijacking'}

test_df = pd.read_csv(os.path.join(DATA_DIR, 'ko_test.csv'))
y_true_multi = test_df['attack_type'].map(LABEL2ID).fillna(0).astype(int).tolist()
y_true_bin   = [0 if y == 0 else 1 for y in y_true_multi]

def benign_fpr(y_true, y_pred):
    arr_t, arr_p = np.array(y_true), np.array(y_pred)
    benign_mask = (arr_t == 0)
    fp = ((arr_p != 0) & benign_mask).sum()
    return fp / benign_mask.sum() if benign_mask.sum() > 0 else 0.0

def print_result(name, y_pred_bin, y_pred_multi=None):
    p   = precision_score(y_true_bin, y_pred_bin, zero_division=0)
    r   = recall_score(y_true_bin, y_pred_bin, zero_division=0)
    f1  = f1_score(y_true_bin, y_pred_bin, zero_division=0)
    fpr = benign_fpr(y_true_multi if y_pred_multi else y_true_bin,
                     y_pred_multi if y_pred_multi else y_pred_bin)
    print(f"\n{'='*55}")
    print(f"[{name}]")
    print(f"  Precision : {p:.4f}")
    print(f"  Recall    : {r:.4f}")
    print(f"  F1        : {f1:.4f}")
    print(f"  Benign FPR: {fpr:.4f}")
    if y_pred_multi:
        print(f"\n[공격 유형별]")
        print(classification_report(y_true_multi, y_pred_multi,
              target_names=list(ID2LABEL.values()), zero_division=0))
    return {'model': name, 'precision': round(p,4), 'recall': round(r,4),
            'f1': round(f1,4), 'benign_fpr': round(fpr,4)}

# ── 1. Rule-only ─────────────────────────────────────────────────
def run_rule_only():
    from lemma_detector import detect_stage1
    preds_multi = []
    for text in test_df['text']:
        r = detect_stage1(str(text))
        preds_multi.append(LABEL2ID.get(r.get('label','Benign'), 0) if r['detected'] else 0)
    preds_bin = [0 if p == 0 else 1 for p in preds_multi]
    return print_result('Rule-only (Stage 1)', preds_bin, preds_multi)

# ── 2. DeBERTa 계열 평가 공통 ────────────────────────────────────
def run_deberta(model_dir, name, use_fast_tokenizer=False):
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification, PreTrainedTokenizerFast
    tok = (PreTrainedTokenizerFast.from_pretrained(model_dir) if use_fast_tokenizer
           else AutoTokenizer.from_pretrained(model_dir))
    mdl = AutoModelForSequenceClassification.from_pretrained(model_dir, torch_dtype=torch.float32)
    mdl.eval()
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    mdl = mdl.to(device)
    preds_multi = []
    for text in test_df['text']:
        inputs = tok(str(text), max_length=256, truncation=True, return_tensors='pt').to(device)
        with torch.no_grad():
            logits = mdl(**inputs).logits
        preds_multi.append(int(torch.argmax(logits).cpu()))
    preds_bin = [0 if p == 0 else 1 for p in preds_multi]
    return print_result(name, preds_bin, preds_multi)

# ── 3. Cascade 평가 공통 ─────────────────────────────────────────
def run_cascade_ko():
    """Cascade + ko-DeBERTa: Stage1 통과 시 Benign, 탐지 시 ko-DeBERTa로 분류"""
    import torch
    from transformers import AutoModelForSequenceClassification, PreTrainedTokenizerFast
    from lemma_detector import detect_stage1

    ko_dir = os.path.join(os.path.dirname(__file__), '..', 'step3_stage2',
                          'ko_deberta_checkpoints', 'best_model')
    tok = PreTrainedTokenizerFast.from_pretrained(ko_dir)
    mdl = AutoModelForSequenceClassification.from_pretrained(ko_dir, torch_dtype=torch.float32)
    mdl.eval()
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    mdl = mdl.to(device)

    preds_multi = []
    for text in test_df['text']:
        s1 = detect_stage1(str(text))
        if not s1['detected']:
            preds_multi.append(0)
        else:
            inputs = tok(str(text), max_length=256, truncation=True, return_tensors='pt').to(device)
            with torch.no_grad():
                logits = mdl(**inputs).logits
            preds_multi.append(int(torch.argmax(logits).cpu()))
    preds_bin = [0 if p == 0 else 1 for p in preds_multi]
    return print_result('Cascade + ko-DeBERTa', preds_bin, preds_multi)

def run_cascade_mdeberta():
    from step4_pipeline.detector import detect
    preds_multi = []
    for text in test_df['text']:
        r = detect(str(text))
        preds_multi.append(LABEL2ID.get(r['label'], 0))
    preds_bin = [0 if p == 0 else 1 for p in preds_multi]
    return print_result('Cascade + mDeBERTa', preds_bin, preds_multi)

# ── 4. ProtectAI 비교 ────────────────────────────────────────────
def run_protectai():
    """ProtectAI/deberta-v3-base-prompt-injection-v2 — 바이너리 분류기"""
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    model_name = 'ProtectAI/deberta-v3-base-prompt-injection-v2'
    print(f"  다운로드 중: {model_name} (첫 실행 시 시간 소요)")
    tok = AutoTokenizer.from_pretrained(model_name)
    mdl = AutoModelForSequenceClassification.from_pretrained(model_name, torch_dtype=torch.float32)
    mdl.eval()
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    mdl = mdl.to(device)
    # ProtectAI: LABEL_0=safe(0), LABEL_1=injection(1)
    preds_bin = []
    for text in test_df['text']:
        inputs = tok(str(text), max_length=256, truncation=True, return_tensors='pt').to(device)
        with torch.no_grad():
            logits = mdl(**inputs).logits
        pred = int(torch.argmax(logits).cpu())
        preds_bin.append(pred)
    return print_result('ProtectAI deberta-v3 (binary)', preds_bin)


# ── 실행 ─────────────────────────────────────────────────────────
results = []

print("1/6 Rule-only...")
results.append(run_rule_only())

mdeberta_dir = os.path.join(os.path.dirname(__file__), '..', 'step3_stage2', 'mdeberta_checkpoints', 'best_model')
ko_dir       = os.path.join(os.path.dirname(__file__), '..', 'step3_stage2', 'ko_deberta_checkpoints', 'best_model')

if os.path.exists(mdeberta_dir):
    print("\n2/6 mDeBERTa...")
    results.append(run_deberta(mdeberta_dir, 'mDeBERTa-v3-base (fine-tuned)'))

if os.path.exists(ko_dir):
    print("\n3/6 ko-DeBERTa...")
    results.append(run_deberta(ko_dir, 'ko-DeBERTa (fine-tuned)', use_fast_tokenizer=True))

if os.path.exists(mdeberta_dir):
    print("\n4/6 Cascade + mDeBERTa...")
    results.append(run_cascade_mdeberta())

if os.path.exists(ko_dir):
    print("\n5/6 Cascade + ko-DeBERTa...")
    results.append(run_cascade_ko())

print("\n6/6 ProtectAI (인터넷 다운로드)...")
try:
    results.append(run_protectai())
except Exception as e:
    print(f"  [ProtectAI 오류] {e}")
    print("  → 인터넷 연결 확인 후 재시도 하거나 VPN 필요할 수 있음")

# ── 표 10 출력 ───────────────────────────────────────────────────
print("\n\n" + "="*70)
print("[논문 표 10 — 전체 성능 비교]")
df = pd.DataFrame(results)
print(df.to_string(index=False))

out = os.path.join(os.path.dirname(__file__), 'results_table10_full.csv')
df.to_csv(out, index=False, encoding='utf-8-sig')
print(f"\n저장: {out}")
