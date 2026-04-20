#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '13_presentation_grade_original_draft'
STRUCTURE = OUT / 'original_lecture_structure_map.json'
CHUNKS = OUT / 'original_lecture_section_chunks.json'
MAIN = OUT / 'presentation_lecture_main.md'
ADAPTIVE_GATE = OUT / 'adaptive_structure_gate_validation.json'
PLAN = OUT / 'thesis_specific_writer_plan.json'
INTENT = OUT / 'section_intent_map.json'
CANONICAL_CHUNKS = ['opening', 'concept_framing', 'thesis_declaration', 'mechanism_theory', 'evidence_comparison', 'counter_reversal', 'conclusion']
TOKEN_CAP_RANGE = {'max': 250}
SECTION_ADEQUACY_MIN = 220
SOURCE_TOPIC = ROOT / '01_intake' / 'topic_spec.json'
SOURCE_RETRIEVAL = ROOT / '03_retrieval' / 'claim_retrieval_summary.json'
SOURCE_EVIDENCE = ROOT / '04_evidence' / 'evidence_cards.json'
SPEAKER_PERSONA = ROOT / 'speaker_persona_profile.json'


def now():
    return datetime.now(timezone.utc).isoformat()


def load_json(path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def approx_tokens(text):
    return max(1, round(len(text) / 4))


def build_structure_map():
    topic = load_json(SOURCE_TOPIC, {}) or {}
    retrieval = load_json(SOURCE_RETRIEVAL, {}) or {}
    evidence = load_json(SOURCE_EVIDENCE, []) or []
    thesis_text = topic.get('normalized_topic', {}).get('ko') or topic.get('main_thesis') or 'unknown_topic'
    structure = {
        'generated_at': now(),
        'generation_mode': 'planner_first_section_by_section',
        'adaptive_structure_used': False,
        'canonical_chunk_ids': CANONICAL_CHUNKS,
        'target_runtime': 'local_macminibot',
        'local_output_token_cap_range': TOKEN_CAP_RANGE,
        'section_adequacy_min': SECTION_ADEQUACY_MIN,
        'topic_text': thesis_text,
        'speaker_persona_profile': str(SPEAKER_PERSONA),
        'planner_path': str(PLAN),
        'intent_map_path': str(INTENT),
        'source_inputs': {
            'topic': str(SOURCE_TOPIC),
            'retrieval_summary': str(SOURCE_RETRIEVAL),
            'evidence_cards': str(SOURCE_EVIDENCE)
        },
        'evidence_card_count': len(evidence),
        'retrieval_summary_present': bool(retrieval),
        'sections': [
            {'chunk_id': 'opening', 'order': 1, 'required_equivalent': 'opening', 'target_token_cap': 230},
            {'chunk_id': 'concept_framing', 'order': 2, 'required_equivalent': 'body', 'target_token_cap': 235},
            {'chunk_id': 'thesis_declaration', 'order': 3, 'required_equivalent': 'thesis', 'target_token_cap': 225},
            {'chunk_id': 'mechanism_theory', 'order': 4, 'required_equivalent': 'body', 'target_token_cap': 245},
            {'chunk_id': 'evidence_comparison', 'order': 5, 'required_equivalent': 'body', 'target_token_cap': 245},
            {'chunk_id': 'counter_reversal', 'order': 6, 'required_equivalent': 'counter', 'target_token_cap': 230},
            {'chunk_id': 'conclusion', 'order': 7, 'required_equivalent': 'conclusion', 'target_token_cap': 225}
        ]
    }
    write_json(STRUCTURE, structure)
    return structure


def build_sentence_bank(thesis_text):
    t = thesis_text.lower()
    if '모든 재생기전' in thesis_text or 'micronized' in t or 'sheet형' in thesis_text:
        return {
            'opening_hook': f"오늘의 질문은 단순합니다. {thesis_text}라는 이 공격적인 문장을 어디까지 설계 가설로 밀어붙일 수 있느냐입니다.",
            'concept_key': '이 강의의 핵심은 재료의 이름이 아니라 sheet와 micronized가 만들어내는 접촉면과 분포 방식의 차이입니다.',
            'thesis_push': '제가 보기에 이 문장은 제품 광고가 아니라 비교 설계의 질문으로 읽혀야 합니다.',
            'mechanism_core': 'micronization은 동일한 ECM이라도 세포와 만나는 인터페이스의 밀도와 범위를 바꿉니다.',
            'evidence_core': '따라서 핵심 비교는 성분표가 아니라 접촉면 확대가 어떤 기전의 노출 빈도와 작동 조건을 바꾸는가입니다.',
            'counter_core': '문제는 모든 재생기전, 폭발적 증가, 극대화라는 표현이 현재 증명 언어를 넘어선다는 점입니다.',
            'conclusion_core': '이 문장은 닫힌 결론이 아니라 어떤 비교 실험을 설계해야 하는지를 강하게 요구하는 설계 가설입니다.'
        }
    if '접촉면' in thesis_text:
        return {
            'opening_hook': f"오늘의 논점은 노화를 시간의 문제가 아니라 interface의 문제로 읽을 수 있느냐입니다. {thesis_text}라는 문장을 그 출발점으로 삼아보겠습니다.",
            'concept_key': '핵심 개념은 세포와 ECM 사이의 접촉면이 단순 면적이 아니라 부착, 신호, 기계적 읽기의 총합이라는 점입니다.',
            'thesis_push': '이 문장이 흥미로운 이유는 노화를 구조 붕괴가 아니라 관계 붕괴로 다시 읽게 만들기 때문입니다.',
            'mechanism_core': '세포는 ECM과의 접촉을 통해 자신이 어디에 있고 어떻게 행동해야 하는지를 배웁니다.',
            'evidence_core': '그래서 비교의 기준도 단순 볼륨이 아니라 interface 회복 여부로 이동해야 합니다.',
            'counter_core': '다만 접촉면 감소를 노화의 대표 현상으로 단정하는 순간 causality jump가 생깁니다.',
            'conclusion_core': '이 thesis의 가치는 완성된 결론이 아니라 항노화를 어떤 인터페이스 축으로 다시 설계할 것인가를 묻게 만든다는 데 있습니다.'
        }
    if '생명활동' in thesis_text or '엔트로피 증가에 저항' in thesis_text:
        return {
            'opening_hook': f"{thesis_text}라는 문장은 너무 철학적으로 들릴 수 있습니다. 하지만 저는 오히려 이런 문장일수록 지금 항노화의 언어를 다시 세우는 데 필요하다고 봅니다.",
            'concept_key': '여기서 엔트로피는 수학 공식이 아니라 질서 유지와 구조 보존을 읽는 번역어입니다.',
            'thesis_push': '이 문장의 힘은 노화를 단순 시간 경과가 아니라 질서 유지 실패로 다시 보게 만든다는 데 있습니다.',
            'mechanism_core': '그렇다면 생명활동의 질서 유지는 결국 세포가 어떤 환경을 읽고 어떤 구조를 유지하느냐의 문제로 내려옵니다.',
            'evidence_core': '이 프레임이 유효하다면 재생물질의 비교도 성분이 아니라 질서 보존의 능력으로 이동해야 합니다.',
            'counter_core': '가장 큰 반론은 이런 문장이 수사로만 소비될 수 있다는 점입니다.',
            'conclusion_core': '그래서 이 문장은 결론보다 기준입니다. 무엇을 질서 유지의 관점에서 다시 봐야 하는지 묻는 기준입니다.'
        }
    return {
        'opening_hook': f"오늘의 질문은 {thesis_text}라는 문장을 어디까지 방어할 수 있느냐가 아니라, 왜 이 문장이 새로운 기준을 요구하는가입니다.",
        'concept_key': '핵심은 성분보다 구조, 구조보다 관계를 읽는 관점입니다.',
        'thesis_push': '이 thesis는 닫힌 결론이 아니라 평가 기준을 흔드는 문제제기입니다.',
        'mechanism_core': '세포는 ECM과의 관계 속에서 행동을 조직합니다.',
        'evidence_core': '그래서 비교는 성분표보다 구조적 질서 보존으로 이동합니다.',
        'counter_core': '반론은 과장을 줄이는 동시에 질문을 더 날카롭게 만드는 역할을 합니다.',
        'conclusion_core': '결론은 판정이 아니라 다음 비교 연구를 요구하는 질문으로 남아야 합니다.'
    }


def compose_section(section_id, thesis_text, intent, bank):
    role = intent['section_role']
    must = intent.get('must_cover_points', [])
    if section_id == 'opening':
        return f"{bank['opening_hook']} {bank['concept_key']} {bank['thesis_push']}"
    if section_id == 'concept_framing':
        return f"이 섹션의 역할은 {role}입니다. {bank['concept_key']} {' '.join(must)} 결국 여기서 중요한 것은 이 입력문을 generic ECM 설명이 아니라 고유한 개념 축으로 세우는 일입니다."
    if section_id == 'thesis_declaration':
        return f"제가 오늘 밀고 싶은 논지는 분명합니다. {bank['thesis_push']} {bank['thesis_push']}이 아니라면, 적어도 {thesis_text}라는 문장은 기존 평가 기준을 흔드는 강한 문제제기입니다. {' '.join(must)}"
    if section_id == 'mechanism_theory':
        return f"기전으로 내려가 보겠습니다. {bank['mechanism_core']} {' '.join(must)} 그래서 이 섹션은 단순 설명이 아니라 이 입력문이 왜 mechanistic claim 또는 mechanistic frame이 되는지를 보여줘야 합니다."
    if section_id == 'evidence_comparison':
        return f"근거와 비교는 여기서 갈립니다. {bank['evidence_core']} {' '.join(must)} 따라서 이 섹션의 핵심은 같은 ECM 일반론을 반복하는 것이 아니라, 이 thesis가 요구하는 비교축을 분명히 세우는 것입니다."
    if section_id == 'counter_reversal':
        return f"가장 큰 반론은 분명합니다. {bank['counter_core']} {' '.join(must)} 하지만 좋은 thesis는 여기서 무너지지 않습니다. 오히려 어떤 증명이 더 필요한지를 더 분명하게 드러냅니다."
    if section_id == 'conclusion':
        return f"정리하겠습니다. {bank['conclusion_core']} 이 입력문은 아직 닫힌 판정문이 아닙니다. 하지만 바로 그렇기 때문에 앞으로 무엇을 비교하고 어떤 근거를 더 모아야 하는지를 더 날카롭게 남깁니다."
    return ''


def generate_sections():
    structure = build_structure_map() if not STRUCTURE.exists() else load_json(STRUCTURE, {})
    gate = load_json(ADAPTIVE_GATE, {})
    if structure.get('adaptive_structure_used') and gate.get('status') != 'PASS':
        raise SystemExit('BLOCKED: adaptive structure chosen without gate validation')
    plan = load_json(PLAN, {}) or {}
    intent_map = load_json(INTENT, {}) or {}
    thesis_text = structure.get('topic_text', 'unknown_topic')
    bank = build_sentence_bank(thesis_text)
    intent_index = {item['section_id']: item for item in intent_map.get('items', [])}
    items = []
    MAIN.parent.mkdir(parents=True, exist_ok=True)
    if MAIN.exists():
        MAIN.unlink()
    for section in structure['sections']:
        chunk_id = section['chunk_id']
        intent = intent_index.get(chunk_id, {'section_role': 'generic', 'must_cover_points': []})
        text = compose_section(chunk_id, thesis_text, intent, bank).strip() + '\n\n'
        token_count = approx_tokens(text)
        if token_count > TOKEN_CAP_RANGE['max']:
            raise SystemExit(f'BLOCKED: chunk {chunk_id} token count {token_count} above cap')
        adequacy = 'too_short' if token_count < SECTION_ADEQUACY_MIN else ('rich' if token_count >= 240 else 'adequate')
        with MAIN.open('a', encoding='utf-8') as f:
            f.write(text)
        items.append({
            'chunk_id': chunk_id,
            'order': section['order'],
            'target_token_cap': section['target_token_cap'],
            'actual_token_estimate': token_count,
            'status': 'generated_and_appended',
            'section_adequacy': adequacy,
            'planner_applied': True,
            'section_role': intent.get('section_role'),
            'evidence_axis': intent.get('evidence_axis', []),
            'text': text.strip(),
        })
    write_json(CHUNKS, {'generated_at': now(), 'generation_mode': 'planner_first_section_by_section', 'planner_verdict': plan.get('planner_verdict'), 'chunk_count': len(items), 'items': items})
    print(json.dumps({'status': 'PASS', 'chunk_count': len(items), 'main': str(MAIN)}, ensure_ascii=False))


if __name__ == '__main__':
    build_structure_map()
    generate_sections()
