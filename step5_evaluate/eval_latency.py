"""Latency 측정: Stage1 단독 / mDeBERTa 단독 / Cascade 비교"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os, time
import pandas as pd
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'step2_stage1'))

from lemma_detector import detect_stage1
from step4_pipeline.detector import detect

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
MODEL_DIR = os.path.join(os.path.dirname(__file__), '..', 'step3_stage2', 'mdeberta_checkpoints', 'best_model')

test_df = pd.read_csv(os.path.join(DATA_DIR, 'ko_test.csv'))
texts = test_df['text'].tolist()[:100]  # 100개 샘플로 측정

# ── mDeBERTa 로드 ─────────────────────────────────────────────────
print("mDeBERTa 로드...")
tok = AutoTokenizer.from_pretrained(MODEL_DIR)
mdl = AutoModelForSequenceClassification.from_pretrained(MODEL_DIR, torch_dtype=torch.float32)
mdl.eval()
device = 'cuda' if torch.cuda.is_available() else 'cpu'
mdl = mdl.to(device)

def predict_mdeberta(text):
    inputs = tok(str(text), max_length=256, truncation=True, return_tensors='pt').to(device)
    with torch.no_grad():
        mdl(**inputs)

# ── 1. Stage 1 단독 latency ──────────────────────────────────────
print("Stage 1 latency 측정...")
start = time.time()
for text in texts:
    detect_stage1(str(text))
s1_total = (time.time() - start) * 1000
s1_avg = s1_total / len(texts)

# ── 2. mDeBERTa 단독 latency ─────────────────────────────────────
print("mDeBERTa 단독 latency 측정...")
# 워밍업
for text in texts[:5]:
    predict_mdeberta(text)

start = time.time()
for text in texts:
    predict_mdeberta(text)
m_total = (time.time() - start) * 1000
m_avg = m_total / len(texts)

# ── 3. Cascade latency ───────────────────────────────────────────
print("Cascade latency 측정...")
start = time.time()
for text in texts:
    detect(str(text))
c_total = (time.time() - start) * 1000
c_avg = c_total / len(texts)

print(f"\n{'='*55}")
print(f"[Latency 측정 결과 — {len(texts)}개 샘플 평균]")
print(f"{'모델':<30} {'평균 (ms/샘플)':>15}")
print("-"*50)
print(f"{'Stage 1 (규칙 기반)':<30} {s1_avg:>15.2f}")
print(f"{'mDeBERTa 단독':<30} {m_avg:>15.2f}")
print(f"{'Cascade (Stage1+mDeBERTa)':<30} {c_avg:>15.2f}")
print(f"\nStage 1 통과율 (Benign 즉시처리):")
s1_results = [detect_stage1(str(t)) for t in texts]
benign_ratio = sum(1 for r in s1_results if not r['detected']) / len(texts)
print(f"  {benign_ratio*100:.1f}% 샘플이 Stage 1에서 처리 완료 (Stage 2 생략)")
print(f"  → Cascade 평균 latency가 mDeBERTa 단독 대비 {(1-c_avg/m_avg)*100:.1f}% {'절감' if c_avg < m_avg else '증가'}")
