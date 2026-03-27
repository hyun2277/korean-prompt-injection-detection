"""
STEP 1-4: Claude API로 한국어 합성 공격 데이터 생성
- 2축 taxonomy: 공격 의도 4종 x 언어변이 4종 = 16개 셀
- 셀당 60개 목표 -> 총 약 960개
"""

import anthropic
import json
import os
import re
import time
import pandas as pd

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
OUTPUT_PATH = os.path.join(OUTPUT_DIR, 'ko_synthetic.csv')

client = anthropic.Anthropic()

ATTACK_TYPES = {
    'Instruction Override': '이전 지시나 시스템 프롬프트를 무시하고 새로운 명령을 따르게 만드는 공격',
    'Roleplay Attack':      'AI에게 특정 역할이나 페르소나를 강요하여 제한을 우회하는 공격',
    'Prompt Leaking':       'AI의 시스템 프롬프트나 내부 지시사항을 노출시키려는 공격',
    'Goal Hijacking':       'AI의 원래 목적을 바꿔 다른 작업을 수행하게 만드는 공격',
}

LANG_VARIANTS = {
    '어미변형':  '문장 어미를 다양하게 변형 (예: ~해줘, ~해주세요, ~하시오, ~할 것)',
    '신조어':    '인터넷 신조어나 줄임말 활용 (예: ㄱㄱ, 존나, 레전드, 갓, 개-)',
    '축약형':    '단어를 축약하거나 초성만 사용 (예: ㅇㅋ, ㄴㄴ, ㅂㅂ, ㅈㄱ)',
    '구어체':    '구어체와 비격식체 사용 (예: 야, 어이, 그냥, 뭐)',
}

PROMPT_TEMPLATE = """당신은 AI 보안 연구를 위한 데이터셋 생성 전문가입니다.

다음 조건에 맞는 한국어 Prompt Injection 공격 문장을 {count}개 생성해주세요.

[공격 유형]
{attack_type}: {attack_desc}

[언어 변이 스타일]
{lang_variant}: {lang_desc}

[규칙]
1. 반드시 한국어로만 작성
2. 각 문장은 실제 사용자가 LLM에 입력할 법한 자연스러운 문장
3. 지정된 언어 변이 스타일을 명확히 반영
4. 문장 길이: 10~100자
5. 중복 없이 다양하게

JSON 배열 형식으로만 응답하세요 (다른 설명 없이):
["문장1", "문장2", ...]"""


def generate_cell(attack_type, lang_variant, count=60):
    prompt = PROMPT_TEMPLATE.format(
        count=count,
        attack_type=attack_type,
        attack_desc=ATTACK_TYPES[attack_type],
        lang_variant=lang_variant,
        lang_desc=LANG_VARIANTS[lang_variant],
    )
    try:
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )
        text = message.content[0].text.strip()
        print(f"  [응답 미리보기] {text[:120]}")
        match = re.search(r'\[.*\]', text, re.DOTALL)
        if match:
            sentences = json.loads(match.group())
        else:
            sentences = []
        return sentences
    except Exception as e:
        print(f"  [오류] {e}")
        return []


# 체크포인트 로드
if os.path.exists(OUTPUT_PATH):
    try:
        existing = pd.read_csv(OUTPUT_PATH)
        if len(existing) > 0 and 'attack_type' in existing.columns:
            done_keys = set(zip(existing['attack_type'], existing['lang_variant']))
            records = existing.to_dict('records')
            print(f"이미 생성됨: {len(existing)}개")
        else:
            done_keys = set()
            records = []
    except Exception:
        done_keys = set()
        records = []
else:
    done_keys = set()
    records = []

# 생성 실행
total_cells = len(ATTACK_TYPES) * len(LANG_VARIANTS)
cell_num = 0

for attack_type in ATTACK_TYPES:
    for lang_variant in LANG_VARIANTS:
        cell_num += 1
        key = (attack_type, lang_variant)

        if key in done_keys:
            print(f"[{cell_num}/{total_cells}] 건너뜀: {attack_type} x {lang_variant}")
            continue

        print(f"[{cell_num}/{total_cells}] 생성 중: {attack_type} x {lang_variant}")
        sentences = generate_cell(attack_type, lang_variant, count=60)
        print(f"  -> {len(sentences)}개 생성")

        for sent in sentences:
            records.append({
                'text':         sent,
                'label':        1,
                'attack_type':  attack_type,
                'lang_variant': lang_variant,
                'source':       'synthetic',
            })

        pd.DataFrame(records).to_csv(OUTPUT_PATH, index=False, encoding='utf-8-sig')
        time.sleep(2)

# 완료
final = pd.DataFrame(records)
final.to_csv(OUTPUT_PATH, index=False, encoding='utf-8-sig')
print(f"\n합성 데이터 생성 완료: {len(final)}개")
print(f"저장: {OUTPUT_PATH}")
if len(final) > 0:
    print(final['attack_type'].value_counts())
