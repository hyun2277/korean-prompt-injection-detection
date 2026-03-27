"""
STEP 3-2: microsoft/mdeberta-v3-base 파인튜닝
- 5-class 분류 (Benign / 공격유형 4종)
- 클래스 가중치 적용 (불균형 처리)
"""

import os
import pandas as pd
import torch
import torch.nn as nn
import numpy as np
from datasets import Dataset
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    TrainingArguments,
    Trainer,
    DataCollatorWithPadding,
)
from sklearn.metrics import f1_score, precision_score, recall_score, accuracy_score
from sklearn.utils.class_weight import compute_class_weight

# ── 설정 ─────────────────────────────────────────────────────────
MODEL_NAME  = "microsoft/mdeberta-v3-base"
DATA_DIR    = os.path.join(os.path.dirname(__file__), '..', 'data')
OUTPUT_DIR  = os.path.join(os.path.dirname(__file__), 'mdeberta_checkpoints')
MAX_LENGTH  = 256
BATCH_SIZE  = 8
EPOCHS      = 5
LR          = 1e-5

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

# ── 데이터 로드 ───────────────────────────────────────────────────
def load_data(split):
    df = pd.read_csv(os.path.join(DATA_DIR, f'ko_{split}.csv'))
    df = df[df['text'].notna()].reset_index(drop=True)
    df['label_id'] = df['attack_type'].map(LABEL2ID).fillna(0).astype(int)
    return df

train_df = load_data('train')
val_df   = load_data('val')
test_df  = load_data('test')

print(f"Train: {len(train_df)} | Val: {len(val_df)} | Test: {len(test_df)}")
print("\n[Train 클래스 분포]")
print(train_df['label_id'].value_counts().sort_index())

# ── 클래스 가중치 계산 ────────────────────────────────────────────
labels_array = train_df['label_id'].values
classes = np.array([0, 1, 2, 3, 4])
weights = compute_class_weight('balanced', classes=classes, y=labels_array)
class_weights = torch.tensor(weights, dtype=torch.float32)
print(f"\n클래스 가중치: {dict(zip(ID2LABEL.values(), weights.round(3)))}")

# ── 토크나이저 ────────────────────────────────────────────────────
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

def tokenize(examples):
    return tokenizer(examples['text'], max_length=MAX_LENGTH, truncation=True, padding=False)

def df_to_dataset(df):
    ds = Dataset.from_dict({'text': df['text'].tolist(), 'labels': df['label_id'].tolist()})
    return ds.map(tokenize, batched=True)

train_ds = df_to_dataset(train_df)
val_ds   = df_to_dataset(val_df)
test_ds  = df_to_dataset(test_df)

# ── 모델 ─────────────────────────────────────────────────────────
model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_NAME, num_labels=5, id2label=ID2LABEL, label2id=LABEL2ID,
    ignore_mismatched_sizes=True,
    dtype=torch.float32,
)

# ── 가중치 적용 커스텀 Trainer ────────────────────────────────────
class WeightedTrainer(Trainer):
    def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
        labels = inputs.pop("labels")
        outputs = model(**inputs)
        logits = outputs.logits
        loss_fn = nn.CrossEntropyLoss(
            weight=class_weights.to(logits.device).to(logits.dtype)
        )
        loss = loss_fn(logits, labels)
        return (loss, outputs) if return_outputs else loss

# ── 평가 함수 ─────────────────────────────────────────────────────
def compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    return {
        'f1':        f1_score(labels, preds, average='macro', zero_division=0),
        'precision': precision_score(labels, preds, average='macro', zero_division=0),
        'recall':    recall_score(labels, preds, average='macro', zero_division=0),
        'accuracy':  accuracy_score(labels, preds),
    }

# ── 학습 설정 ─────────────────────────────────────────────────────
args = TrainingArguments(
    output_dir=OUTPUT_DIR,
    num_train_epochs=EPOCHS,
    per_device_train_batch_size=BATCH_SIZE,
    per_device_eval_batch_size=BATCH_SIZE,
    learning_rate=LR,
    warmup_steps=100,
    weight_decay=0.01,
    max_grad_norm=1.0,
    fp16=False,
    bf16=False,
    eval_strategy='epoch',
    save_strategy='epoch',
    load_best_model_at_end=True,
    metric_for_best_model='f1',
    logging_steps=50,
    report_to='none',
)

trainer = WeightedTrainer(
    model=model,
    args=args,
    train_dataset=train_ds,
    eval_dataset=val_ds,
    processing_class=tokenizer,
    data_collator=DataCollatorWithPadding(tokenizer),
    compute_metrics=compute_metrics,
)

# ── 학습 실행 ─────────────────────────────────────────────────────
print(f"\nGPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'}")
print("학습 시작...")
trainer.train()

# ── 테스트셋 평가 ─────────────────────────────────────────────────
print("\nTest셋 평가 중...")
results = trainer.evaluate(test_ds)
print(results)

# ── 모델 저장 ─────────────────────────────────────────────────────
best_path = os.path.join(OUTPUT_DIR, 'best_model')
trainer.save_model(best_path)
tokenizer.save_pretrained(best_path)
print(f"\n저장 완료: {best_path}")
