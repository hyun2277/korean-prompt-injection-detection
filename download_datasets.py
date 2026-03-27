"""
데이터셋 다운로드 스크립트
저장 위치: C:\Users\sh050\Desktop\3-1 캡스톤\개발\data\
"""
from datasets import load_dataset
import pandas as pd
import os

SAVE_DIR = r"C:\Users\sh050\Desktop\3-1 캡스톤\개발\data"
os.makedirs(SAVE_DIR, exist_ok=True)

# ── 1. deepset/prompt-injections ──────────────────────────────────
print("=" * 50)
print("[1/3] deepset/prompt-injections 다운로드 중...")
ds1 = load_dataset("deepset/prompt-injections")
df1 = pd.concat([ds1[split].to_pandas() for split in ds1.keys()], ignore_index=True)
df1.to_csv(os.path.join(SAVE_DIR, "deepset_prompt_injections.csv"), index=False, encoding="utf-8-sig")
print(f"  완료: {len(df1)}개 저장")
print(f"  컬럼: {list(df1.columns)}")
print(f"  라벨 분포:\n{df1['label'].value_counts().to_string()}")

# ── 2. jackhhao/jailbreak-classification ─────────────────────────
print("\n" + "=" * 50)
print("[2/3] jackhhao/jailbreak-classification 다운로드 중...")
ds2 = load_dataset("jackhhao/jailbreak-classification")
df2 = pd.concat([ds2[split].to_pandas() for split in ds2.keys()], ignore_index=True)
df2.to_csv(os.path.join(SAVE_DIR, "jackhhao_jailbreak.csv"), index=False, encoding="utf-8-sig")
print(f"  완료: {len(df2)}개 저장")
print(f"  컬럼: {list(df2.columns)}")
print(f"  라벨 분포:\n{df2.iloc[:, -1].value_counts().to_string()}")

# ── 3. xTRam1/safe-guard-prompt-injection ────────────────────────
print("\n" + "=" * 50)
print("[3/3] xTRam1/safe-guard-prompt-injection 다운로드 중...")
ds3 = load_dataset("xTRam1/safe-guard-prompt-injection")
df3 = pd.concat([ds3[split].to_pandas() for split in ds3.keys()], ignore_index=True)
df3.to_csv(os.path.join(SAVE_DIR, "xtram1_safeguard.csv"), index=False, encoding="utf-8-sig")
print(f"  완료: {len(df3)}개 저장")
print(f"  컬럼: {list(df3.columns)}")
print(f"  라벨 분포:\n{df3['label'].value_counts().to_string()}")

# ── 요약 ─────────────────────────────────────────────────────────
print("\n" + "=" * 50)
print("전체 요약")
print(f"  deepset:  {len(df1):,}개")
print(f"  jackhhao: {len(df2):,}개")
print(f"  xTRam1:   {len(df3):,}개")
print(f"  합계:     {len(df1)+len(df2)+len(df3):,}개")
print(f"\n저장 위치: {SAVE_DIR}")
