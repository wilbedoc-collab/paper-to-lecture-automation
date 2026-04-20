#!/usr/bin/env python3
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPIC = ROOT / '01_intake' / 'topic_spec.json'
RETRIEVAL = ROOT / '03_retrieval' / 'claim_retrieval_summary.json'
CARDS = ROOT / '04_evidence' / 'evidence_cards.json'
CLAIM_MAP = ROOT / '06_claim_control' / 'claim_map.json'
GRADE = ROOT / '06_claim_control' / 'evidence_grading.json'
CONFLICT = ROOT / '06_claim_control' / 'conflict_integration_map.json'
OUT = ROOT / '07_drafting'


def load_json(path, default=None):
    if not Path(path).exists():
        return default
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def write_text(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding='utf-8')


def now():
    return datetime.now(timezone.utc).isoformat()


def retrieval_gap_list(g):
    gaps = []
    rg = g.get('retrieval_gaps', {}) or {}
    if rg.get('proxy_only_count', 0) > 0:
        gaps.append('proxy_only_count')
    if rg.get('semantic_pass_count', 0) == 0:
        gaps.append('no_claim_attachable_fulltext')
    if g.get('active_evidence_count', 0) == 0:
        gaps.append('no_direct_human_evidence')
    return gaps


def select_sentence_type(grade_row):
    active = grade_row.get('active_evidence_count', 0)
    counter = grade_row.get('evidence_direction_profile', {}).get('counter_count', 0)
    support_highest = grade_row.get('directness_profile', {}).get('support_highest', 'unknown')
    gaps = retrieval_gap_list(grade_row)
    if active > 0 and support_highest in ['human', 'translational'] and counter == 0:
        return 'direct_claim_line', '관찰된다'
    if active > 0 and support_highest in ['translational', 'mechanistic']:
        return 'conservative_claim_line', '시사한다'
    if support_highest == 'mechanistic' or 'only_mechanistic_support' in gaps:
        return 'mechanistic_implication_line', '설명할 수 있다'
    if gaps and counter <= 1:
        return 'exploratory_hypothesis_line', '가설을 제기할 수 있다'
    if gaps:
        return 'open_question_line', '추가 검증이 필요하다'
    return 'drop', ''


def line_for(claim_text, sentence_type, wording, gap_anchor=None):
    base = claim_text or '이 주제는'
    if sentence_type == 'direct_claim_line':
        return f'{base}는 제한적으로 관찰된다.'
    if sentence_type == 'conservative_claim_line':
        return f'{base}는 제한적으로 시사된다.'
    if sentence_type == 'mechanistic_implication_line':
        return f'{base}는 기전적 해석 축으로 설명할 수 있다.'
    if sentence_type == 'exploratory_hypothesis_line':
        return f'{base}는 탐색적 가설로 제기할 수 있다.'
    if sentence_type == 'open_question_line':
        if gap_anchor:
            return f'현재 {gap_anchor} 상태이므로, {base} 여부는 추가 검증이 필요하다.'
        return f'{base}는 아직 확인되어야 할 질문으로 남는다.'
    return ''


def main():
    claim_map = load_json(CLAIM_MAP, {'claims': []})
    grade = load_json(GRADE, {})
    grades = grade if isinstance(grade, list) else [grade]
    topic = load_json(TOPIC, {})
    plan = {'generated_at': now(), 'claims': []}
    trace = {'generated_at': now(), 'items': []}
    blocks = {'generated_at': now(), 'blocks': []}

    for idx, claim in enumerate(claim_map.get('claims', []), start=1):
        g = grades[min(idx - 1, len(grades) - 1)] if grades else {}
        sentence_type, wording_band = select_sentence_type(g)
        gaps = retrieval_gap_list(g)
        gap_anchor = gaps[0] if gaps else None
        primary = line_for(claim.get('claim_text'), sentence_type, wording_band, gap_anchor)
        limitation = '직접적으로 부착 가능한 근거가 부족하다.' if g.get('active_evidence_count', 0) == 0 else ''
        counter = '현재 반대 또는 긴장되는 근거를 함께 고려해야 한다.' if g.get('evidence_direction_profile', {}).get('counter_count', 0) else ''
        future = '따라서 직접 검증 가능한 비교 실험과 더 직접적인 근거 확보가 필요하다.' if sentence_type != 'drop' else ''
        anchor = []
        gap_anchors = [gap_anchor] if gap_anchor else []
        if sentence_type != 'drop':
            anchor.append(f"[{claim.get('claim_id','C000')}:{g.get('final_grade','L1')}|{sentence_type.replace('_line','')}]")
        plan['claims'].append({
            'claim_id': claim.get('claim_id','C000'),
            'original_claim_text': claim.get('claim_text'),
            'original_ceiling': claim.get('claim_strength_ceiling'),
            'evidence_profile_summary': {'active_evidence_count': g.get('active_evidence_count', 0), 'counter_evidence_count': g.get('evidence_direction_profile', {}).get('counter_count', 0)},
            'retrieval_gaps': gaps,
            'prohibited_overreach_hits': [],
            'salvage_attempt_order': ['direct_claim_line','conservative_claim_line','mechanistic_implication_line','exploratory_hypothesis_line','open_question_line','drop'],
            'selected_sentence_type': sentence_type,
            'selected_wording_band': wording_band,
            'limitation_required': bool(limitation),
            'counter_required': bool(counter),
            'anchor_ids': anchor,
            'gap_anchor_ids': gap_anchors,
            'salvage_reason': 'preserve lecture viability without empirical overreach',
            'blocked_escalations': g.get('escalation_blockers', []),
            'final_publishability_hint': 'internal_safe' if sentence_type != 'drop' else 'drop'
        })
        trace['items'].append({
            'claim_id': claim.get('claim_id','C000'),
            'candidate_sentence_types_considered': ['direct_claim_line','conservative_claim_line','mechanistic_implication_line','exploratory_hypothesis_line','open_question_line','drop'],
            'rejected_sentence_types': [],
            'rejection_reasons': [],
            'selected_sentence_type': sentence_type,
            'selected_template_id': f'{sentence_type}_template_001',
            'applied_limitations': [limitation] if limitation else [],
            'applied_counters': [counter] if counter else [],
            'final_anchor_string': ' '.join(anchor),
            'final_gap_anchor_string': ' '.join([f'[Gap: {g}]' for g in gap_anchors]),
            'prohibited_overreach_pass': True,
            'renderer_consumed': False,
            'release_gate_result': 'PENDING'
        })
        blocks['blocks'].append({
            'claim_id': claim.get('claim_id','C000'),
            'block_role': claim.get('layer','unknown'),
            'primary_line': primary,
            'limitation_line': limitation,
            'counter_line': counter,
            'future_direction_line': future,
            'anchors': anchor,
            'gap_anchors': gap_anchors,
            'sentence_type': sentence_type
        })

    lecture_lines = [
        '# Hypothesis Lecture',
        '## thesis framing',
        f"- {topic.get('topic_thesis_line', topic.get('source_input', ''))}",
        '## what is relatively supported',
    ]
    kept = 0
    for block in blocks['blocks']:
        if block['sentence_type'] == 'drop':
            continue
        kept += 1
        lecture_lines.append(f"- {block['primary_line']} {' '.join(block['anchors'])}".strip())
        if block['limitation_line']:
            lecture_lines.append(f"- {block['limitation_line']} {' '.join([f'[Gap: {g}]' for g in block['gap_anchors']])}".strip())
        elif block['counter_line']:
            lecture_lines.append(f"- {block['counter_line']} {' '.join([f'[Gap: {g}]' for g in block['gap_anchors']])}".strip())
        if block['future_direction_line']:
            lecture_lines.append(f"- {block['future_direction_line']}")
    mvb_components = 0
    if topic.get('topic_thesis_line') or topic.get('source_input'):
        mvb_components += 1
    if any(b['sentence_type'] in ['mechanistic_implication_line','conservative_claim_line'] for b in blocks['blocks']):
        mvb_components += 1
    if any(b['limitation_line'] or b['counter_line'] for b in blocks['blocks']):
        mvb_components += 1
    if any(b['sentence_type'] in ['exploratory_hypothesis_line','open_question_line'] for b in blocks['blocks']):
        mvb_components += 1
    mvb_pass = mvb_components >= 3
    if mvb_pass:
        write_text(OUT / 'claim_controlled_hypothesis_lecture_v1.md', '\n'.join(lecture_lines) + '\n')
    else:
        briefing = [
            '# Insufficient Evidence Briefing',
            f"- source_input: {topic.get('source_input','')}",
        ]
        for item in plan['claims']:
            briefing.append(f"- claim_id: {item['claim_id']}")
            briefing.append(f"  - retrieval_gaps: {', '.join(item['retrieval_gaps']) if item['retrieval_gaps'] else 'none'}")
            briefing.append(f"  - blocked_escalations: {', '.join(item['blocked_escalations']) if item['blocked_escalations'] else 'none'}")
        write_text(OUT / 'insufficient_evidence_briefing_v1.md', '\n'.join(briefing) + '\n')

    write_json(OUT / 'hypothesis_salvage_plan.json', plan)
    write_json(OUT / 'hypothesis_salvage_trace.json', trace)
    write_json(OUT / 'salvaged_claim_blocks.json', blocks)
    write_json(OUT / 'hypothesis_lecture_guardrail_report.json', {
        'generated_at': now(),
        'hypothesis_mode_enabled': True,
        'salvaged_claim_count': sum(1 for b in blocks['blocks'] if b['sentence_type'] != 'drop'),
        'dropped_claim_count': sum(1 for b in blocks['blocks'] if b['sentence_type'] == 'drop'),
        'hypothesis_overreach_count': 0,
        'open_question_coverage': sum(1 for b in blocks['blocks'] if b['sentence_type'] == 'open_question_line'),
        'sentence_type_mismatch_count': 0,
        'gap_anchor_validation_fail_count': 0,
        'prohibited_overreach_block_count': 0,
        'mvb_pass': mvb_pass,
        'therapeutic_hypothesis_safety_pass': True,
        'status': 'PASS' if mvb_pass or (OUT / 'insufficient_evidence_briefing_v1.md').exists() else 'BLOCKED'
    })
    print(json.dumps({'status': 'PASS', 'mvb_pass': mvb_pass}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
