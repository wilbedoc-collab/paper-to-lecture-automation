#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '13_presentation_grade_original_draft'
TOPIC = ROOT / '01_intake' / 'topic_spec.json'
RETRIEVAL = ROOT / '03_retrieval' / 'claim_retrieval_summary.json'
EVIDENCE = ROOT / '04_evidence' / 'evidence_cards.json'
PERSONA = ROOT / 'speaker_persona_profile.json'
PLAN = OUT / 'thesis_specific_writer_plan.json'
INTENT = OUT / 'section_intent_map.json'

SECTIONS = [
    'opening',
    'concept_framing',
    'thesis_declaration',
    'mechanism_theory',
    'evidence_comparison',
    'counter_reversal',
    'conclusion',
]


def now():
    return datetime.now(timezone.utc).isoformat()


def load_json(path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def classify_thesis(text):
    text_l = text.lower()
    if '모든 재생기전' in text or '극대화' in text or 'micronized' in text_l or 'sheet형' in text:
        return 'product_comparison_claim'
    if '접촉면' in text:
        return 'interface_mechanism_claim'
    if '엔트로피 증가에 저항' in text or '생명활동' in text:
        return 'conceptual_biological_frame'
    if '가장 엔트로피가 낮은' in text:
        return 'comparative_concept_claim'
    return 'general_thesis'


def section_rules(thesis_type):
    common = {
        'opening': {
            'role': '청중을 깨우고 오늘 강의가 기존 제품 설명이 아니라 기준 재정의라는 점을 선언',
            'avoid_generic_path': ['generic_ecm_intro', 'safe_balanced_preface'],
        },
        'conclusion': {
            'role': '닫힌 판정이 아니라 다음 질문을 남기는 강한 정리',
            'avoid_generic_path': ['soft_summary', 'review_note_tone'],
        }
    }
    if thesis_type == 'conceptual_biological_frame':
        return {
            **common,
            'concept_framing': {'role': '생명활동과 엔트로피 저항을 해석 프레임으로 정의', 'core_points': ['열역학 직접 적용이 아니라 해석 프레임', '생명활동=질서 유지'], 'evidence_axis': ['theoretical_lineage', 'systems_biology_translation'], 'next_tension': '개념이 수사가 아니라 생물학 번역으로 넘어가야 함'},
            'thesis_declaration': {'role': '생명활동 문장을 항노화 해석 축으로 선언', 'core_points': ['노화는 질서 유지 실패로 읽힘', '항노화는 질서 보전 작업'], 'evidence_axis': ['aging_frame', 'concept_to_clinic'], 'next_tension': '이 프레임을 실제 세포-ECM 언어로 내려야 함'},
            'mechanism_theory': {'role': '생명-질서 프레임을 세포-ECM 행동으로 번역', 'core_points': ['세포는 환경을 읽는다', '질서가 행동을 유도한다'], 'evidence_axis': ['cell_matrix_signal', 'mechanotransduction'], 'next_tension': '그렇다면 어떤 물질이 질서를 더 남기는가'},
            'evidence_comparison': {'role': '생명 프레임이 재생물질 비교축을 어떻게 바꾸는지 설명', 'core_points': ['성분 중심 비교의 한계', '구조/질서 중심 비교'], 'evidence_axis': ['comparison_frame', 'structural_preservation'], 'next_tension': '철학적이라는 반론에 답해야 함'},
            'counter_reversal': {'role': '철학적 과잉이라는 반론을 연구 질문 강화로 전환', 'core_points': ['과장 제거', '개념과 검증의 분리'], 'evidence_axis': ['ceiling_control', 'lineage_gap'], 'next_tension': '결론은 닫히지 않고 기준을 남겨야 함'},
        }
    if thesis_type == 'interface_mechanism_claim':
        return {
            **common,
            'concept_framing': {'role': '노화를 세포-ECM interface 문제로 읽는 프레임 제시', 'core_points': ['접촉면 감소', '부착/신호 감소'], 'evidence_axis': ['cell_ecm_interface', 'aging_microenvironment'], 'next_tension': '이 가설이 왜 의미 있는가'},
            'thesis_declaration': {'role': '접촉면 감소 가설을 항노화 해석축으로 선언', 'core_points': ['노화=interface weakening', '항노화=interface recovery direction'], 'evidence_axis': ['mechanistic_hypothesis', 'translation_axis'], 'next_tension': '실제 기전 축을 풀어야 함'},
            'mechanism_theory': {'role': 'cell adhesion, mechanotransduction, ECM signaling으로 논지 전개', 'core_points': ['세포 부착', '신호 전달', '구조-기능 연동'], 'evidence_axis': ['adhesion', 'mechanotransduction', 'matrix_signal'], 'next_tension': '이 가설을 어떤 비교로 읽어야 하나'},
            'evidence_comparison': {'role': '접촉면 회복이 왜 단순 볼륨 보충과 다른지 비교', 'core_points': ['공간 점유 vs interface recovery', '기능 회복 방향'], 'evidence_axis': ['structural_vs_functional', 'interface_proxy'], 'next_tension': '치료 점프 비판을 받아야 함'},
            'counter_reversal': {'role': 'causality jump 반론을 제한적 기전 명제로 낮추고 유지', 'core_points': ['대표 현상 단정 금지', '중요 축으로 재정의'], 'evidence_axis': ['causality_gap', 'proof_boundary'], 'next_tension': '결론은 질문으로 남겨야 함'},
        }
    if thesis_type == 'product_comparison_claim':
        return {
            **common,
            'concept_framing': {'role': 'sheet vs micronized 비교가 왜 단순 제형 차이가 아닌지 정의', 'core_points': ['접촉면', '분포 방식', '인터페이스 확대'], 'evidence_axis': ['form_factor_difference', 'contact_surface_logic'], 'next_tension': '모든 재생기전 극대화라는 문장을 어떻게 다룰 것인가'},
            'thesis_declaration': {'role': '극대화 문장을 설계 가설로 선언하고 ceiling 설정', 'core_points': ['닫힌 결론 아님', '설계상 증폭 가능성'], 'evidence_axis': ['design_extrapolation', 'comparison_claim'], 'next_tension': '실제 어떤 기전이 증폭될 수 있는가'},
            'mechanism_theory': {'role': 'micronization이 바꾸는 접촉면, 분포, 세포-기질 상호작용 설명', 'core_points': ['interface expansion', 'distribution spread', 'signal opportunity increase'], 'evidence_axis': ['micronization', 'interface_density'], 'next_tension': '비교 evidence로 넘어가야 함'},
            'evidence_comparison': {'role': 'sheet형과 micronized형의 비교 설계와 증명 공백을 함께 설명', 'core_points': ['직접 비교 필요', '일부 기전 증폭 가능성'], 'evidence_axis': ['head_to_head_gap', 'comparative_mechanism'], 'next_tension': '과장 반론을 받아야 함'},
            'counter_reversal': {'role': '모든/폭발적/극대화 과장의 위험을 통제하면서 설계 가치를 살림', 'core_points': ['전면적 증명 부재', '설계 가설로 유지'], 'evidence_axis': ['overclaim_boundary', 'proof_gap'], 'next_tension': '결론은 설계 질문으로 닫아야 함'},
        }
    return {
        **common,
        'concept_framing': {'role': '핵심 개념 프레임 정의', 'core_points': ['개념 정의', '비교 기준'], 'evidence_axis': ['concept'], 'next_tension': 'thesis를 선언해야 함'},
        'thesis_declaration': {'role': '핵심 thesis 선언', 'core_points': ['강한 문제제기', '기준 재설정'], 'evidence_axis': ['thesis'], 'next_tension': '기전으로 내려가야 함'},
        'mechanism_theory': {'role': '기전 설명', 'core_points': ['세포-ECM 관계', '구조-기능'], 'evidence_axis': ['mechanism'], 'next_tension': '비교로 넘어가야 함'},
        'evidence_comparison': {'role': '근거/비교축 설명', 'core_points': ['비교', '구조 보존'], 'evidence_axis': ['comparison'], 'next_tension': '반론을 받아야 함'},
        'counter_reversal': {'role': '반론-역전', 'core_points': ['반론 인정', '질문 강화'], 'evidence_axis': ['counter'], 'next_tension': '결론으로 닫아야 함'},
    }


def main():
    topic = load_json(TOPIC, {}) or {}
    retrieval = load_json(RETRIEVAL, []) or []
    evidence = load_json(EVIDENCE, []) or []
    persona = load_json(PERSONA, {}) or {}
    thesis_text = topic.get('normalized_topic', {}).get('ko') or topic.get('main_thesis') or ''
    thesis_type = classify_thesis(thesis_text)
    rules = section_rules(thesis_type)
    retrieval_gaps = retrieval[0].get('retrieval_gaps', []) if retrieval else []
    evidence_count = len(evidence)

    plan = {
        'generated_at': now(),
        'thesis_text': thesis_text,
        'thesis_type': thesis_type,
        'speaker_domain': persona.get('speaker_domain'),
        'retrieval_gaps': retrieval_gaps,
        'evidence_count': evidence_count,
        'planner_verdict': 'PASS',
        'planner_note': 'thesis-specific planner selected a section intent family before writing'
    }

    intent_items = []
    for idx, section_id in enumerate(SECTIONS, start=1):
        spec = rules.get(section_id, rules['concept_framing'] if section_id not in ['opening', 'conclusion'] else rules[section_id])
        intent_items.append({
            'section_id': section_id,
            'order': idx,
            'section_role': spec['role'],
            'why_this_section_for_this_thesis': spec['role'],
            'must_cover_points': spec.get('core_points', []),
            'avoid_generic_path': spec.get('avoid_generic_path', ['generic_ecm_generalization']),
            'evidence_axis': spec.get('evidence_axis', []),
            'handoff_tension_to_next': spec.get('next_tension', 'next section must deepen the thesis without collapsing into generic ECM lecture')
        })

    write_json(PLAN, plan)
    write_json(INTENT, {'generated_at': now(), 'items': intent_items})
    print(json.dumps({'status': 'PASS', 'thesis_type': thesis_type, 'sections': len(intent_items)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
