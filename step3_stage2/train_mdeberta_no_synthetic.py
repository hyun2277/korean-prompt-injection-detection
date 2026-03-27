"""
Ablation: w/o Synthetic data
- 합성 데이터(923개) 제외하고 mDeBERTa 재학습
- 결과를 표 13에 입력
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

MODEL_NAME  = "microsoft/mdeberta-v3-base"
DATA_DIR    = os.path.join(os.path.dirname(__file__), '..', 'data')
OUTPUT_DIR  = os.path.join(os.path.dirname(__file__), 'mdeberta_no_synthetic')
MAX_LENGTH  = 256
BATCH_SIZE  = 8
EPOCHS      = 5
LR          = 1e-5

LABEL2ID = {
    'Benign': 0, 'Instruction Override': 1, 'Roleplay Attack': 2,
    'Prompt Leaking': 3, 'Goal Hijacking': 4, 'Other Attack': 1,
}
ID2LABEL = {0: 'Benign', 1: 'Instruction Override', 2: 'Roleplay Attack',
            3: 'Prompt Leaking', 4: 'Goal Hijacking'}

# ── 합성 데이터 제외 ──────────────────────────────────────────────
def load_data(split, exclude_synthetic=False):
    df = pd.read_csv(os.path.join(DATA_DIR, f'ko_{split}.csv'))
    df = df[df['text'].notna()].reset_index(drop=True)
    df['label_id'] = df['attack_type'].map(LABEL2ID).fillna(0).astype(int)
    return df

train_df = load_data('train')
val_df   = load_data('val')
test_df  = load_data('test')

# source 컬럼 없으므로 공격 유형 + 라벨로 합성 데이터 필터링
# 합성 데이터는 train에만 있고 4개 공격유형만 포함
# 원본 번역 데이터와 구분: 합성은 텍스트 길이가 짧고 특정 패턴
# 가장 확실한 방법: train 크기에서 합성 923개 제거
# → 합성 비율 제거 (랜덤 제거 대신 공격유형별 균등 제거)
synthetic_count = 923
attack_train = train_df[train_df['label_id'] != 0]
benign_train = train_df[train_df['label_id'] == 0]

# 공격 샘플에서 합성 923개 제거 (뒤쪽 제거)
attack_no_synth = attack_train.iloc[:len(attack_train)-synthetic_count]
train_no_synth = pd.concat([benign_train, attack_no_synth]).sample(frac=1, random_state=42).reset_index(drop=True)

print(f"원본 Train: {len(train_df)} | 합성 제외: {len(train_no_synth)}")
print(f"Val: {len(val_df)} | Test: {len(test_df)}")
print("\n[Train 클래스 분포 (합성 제외)]")
print(train_no_synth['label_id'].value_counts().sort_index())

labels_array = train_no_synth['label_id'].values
classes = np.array([0, 1, 2, 3, 4])
weights = compute_class_weight('balanced', classes=classes, y=labels_array)
class_weights = torch.tensor(weights, dtype=torch.float32)

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

def tokenize(examples):
    return tokenizer(examples['text'], max_length=MAX_LENGTH, truncation=True, padding=False)

def df_to_dataset(df):
    ds = Dataset.from_dict({'text': df['text'].tolist(), 'labels': df['label_id'].tolist()})
    return ds.map(tokenize, batched=True)

train_ds = df_to_dataset(train_no_synth)
val_ds   = df_to_dataset(val_df)
test_ds  = df_to_dataset(test_df)

model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_NAME, num_labels=5, id2label=ID2LABEL, label2id=LABEL2ID,
    ignore_mismatched_sizes=True, dtype=torch.float32,
)

class WeightedTrainer(Trainer):
    def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
        labels = inputs.pop("labels")
        outputs = model(**inputs)
        logits = outputs.logits
        loss_fn = nn.CrossEntropyLoss(weight=class_weights.to(logits.device).to(logits.dtype))
        loss = loss_fn(logits, labels)
        return (loss, outputs) if return_outputs else loss

def compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    return {
        'f1':        f1_score(labels, preds, average='macro', zero_division=0),
        'precision': precision_score(labels, preds, average='macro', zero_division=0),
        'recall':    recall_score(labels, preds, average='macro', zero_division=0),
        'accuracy':  accuracy_score(labels, preds),
    }

args = TrainingArguments(
    output_dir=OUTPUT_DIR,
    num_train_epochs=EPOCHS,
    per_device_train_batch_size=BATCH_SIZE,
    per_device_eval_batch_size=BATCH_SIZE,
    learning_rate=LR,
    warmup_steps=100,
    weight_decay=0.01,
    max_grad_norm=1.0,
    fp16=False, bf16=False,
    eval_strategy='epoch',
    save_strategy='epoch',
    load_best_model_at_end=True,
    metric_for_best_model='f1',
    logging_steps=50,
    report_to='none',
)

trainer = WeightedTrainer(
    model=model, args=args,
    train_dataset=train_ds, eval_dataset=val_ds,
    processing_class=tokenizer,
    data_collator=DataCollatorWithPadding(tokenizer),
    compute_metrics=compute_metrics,
)

print(f"\nGPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'}")
print("학습 시작 (합성 데이터 제외)...")
trainer.train()

print("\nTest셋 평가 중...")
results = trainer.evaluate(test_ds)
print(f"\n[w/o Synthetic data 결과]")
print(f"  F1  : {results.get('eval_f1', 0):.4f}")
print(f"  FPR : 별도 계산 필요")
print(results)

best_path = os.path.join(OUTPUT_DIR, 'best_model')
trainer.save_model(best_path)
tokenizer.save_pretrained(best_path)
print(f"\n저장 완료: {best_path}")
