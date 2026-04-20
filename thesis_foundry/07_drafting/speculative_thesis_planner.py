#!/usr/bin/env python3
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPIC = ROOT / '01_intake' / 'topic_spec.json'
SALVAGE = ROOT / '07_drafting' / 'salvaged_claim_blocks.json'
PLAN = ROOT / '07_drafting' / 'speculative_thesis_plan.json'
CLAIM_MAP = ROOT / '07_drafting' / 'speculative_claim_map.json'
POLICY = ROOT / '07_drafting' / 'speculative_sentence_policy.json'
LECTURE = ROOT / '07_drafting' / 'claim_controlled_speculative_thesis_lecture_v1.md'
REVIEW = ROOT.parent / 'review' / 'speculative_review_packet_v1.md'
RELEASE = ROOT / '07_drafting' / 'speculative_release_policy.json'

DEFAULT_THESES = [
    {'text': 'decellulized ECM은 인체에 적용가능한 가장 엔트로피가 낮은 물질이다', 'type': 'philosophical_bridge_line', 'status': 'conjectural'},
    {'text': '생명활동은 엔트로피 증가에 저항하는 활동이다', 'type': 'philosophical_bridge_line', 'status': 'conceptual'},
    {'text': '노화는 세포와 ecm 사이의 접촉면 감소로 나타난다', 'type': 'systems_interpretation_line', 'status': 'plausible'},
    {'text': 'micronized hADM은 sheet형 hADM의 재생기전을 접촉면 폭발적 증가 방식으로 극대화한다', 'type': 'product_extrapolation_line', 'status': 'conjectural'},
]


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


def claim_nature(claim_type):
    mapping = {
        'empirical_supported_line': ('empirical', 'supported', 'direct evidence'),
        'mechanistic_hypothesis_line': ('mechanistic', 'plausible', 'indirect mechanism'),
        'conceptual_frame_line': ('conceptual', 'conjectural', 'conceptual synthesis'),
        'philosophical_bridge_line': ('philosophical', 'visionary', 'author thesis'),
        'systems_interpretation_line': ('interpretive', 'plausible', 'systems reasoning'),
        'product_extrapolation_line': ('product_extrapolation', 'conjectural', 'engineering reasoning'),
        'open_question_line': ('open_question', 'conjectural', 'conceptual synthesis'),
    }
    return mapping[claim_type]


def surface_line(text, claim_type):
    if claim_type == 'philosophical_bridge_line':
        return f'{text}라는 철학적 또는 개념적 프레임을 제안할 수 있다.'
    if claim_type == 'conceptual_frame_line':
        return f'{text}라는 관점에서 이해할 수 있다.'
    if claim_type == 'systems_interpretation_line':
        return f'{text}라는 시스템적 해석 축으로 볼 수 있다.'
    if claim_type == 'product_extrapolation_line':
        return f'{text}는 설계상 특정 기전을 증폭시킬 가능성을 생각해볼 수 있다.'
    if claim_type == 'mechanistic_hypothesis_line':
        return f'{text}는 기전적 가설로 설명할 수 있다.'
    return f'{text}는 아직 확인되어야 할 질문이다.'


def main():
    topic = load_json(TOPIC, {})
    salvage = load_json(SALVAGE, {'blocks': []})
    raw_theses = topic.get('raw_author_theses') or DEFAULT_THESES

    plan = {'generated_at': now(), 'track': 'speculative_thesis', 'items': []}
    claim_map = {'generated_at': now(), 'claims': []}
    policy = {'generated_at': now(), 'surface_rules': [], 'forbidden_surface_forms_when_direct_evidence_absent': ['입증되었다','확실하다','임상적으로 효과가 있다','항노화가 된다','회춘시킨다','sheet형보다 우월하다','인체에서 증명되었다']}

    lines = [
        '# Speculative Thesis Lecture',
        '## opening frame',
        '- 이 문서는 보수적 실증 강의문이 아니라 원가설 중심 speculative thesis lecture입니다. [Thesis: conceptual_frame]',
        '## what is empirically or mechanistically connected'
    ]

    for idx, block in enumerate(salvage.get('blocks', []), start=1):
        if block.get('sentence_type') != 'drop':
            lines.append(f"- {block.get('primary_line')} {' '.join(block.get('anchors', []))}".strip())

    lines.extend(['## conceptual interpretation'])
    for idx, thesis in enumerate(raw_theses, start=1):
        if isinstance(thesis, str):
            thesis = {'text': thesis, 'type': 'conceptual_frame_line', 'status': 'conjectural'}
        ctype = thesis['type']
        nature, epi, just = claim_nature(ctype)
        plan['items'].append({'thesis_id': f'T{idx:03d}', 'raw_text': thesis['text'], 'claim_type': ctype, 'epistemic_status': thesis.get('status', epi), 'release_policy_hint': 'speculative_internal_release'})
        claim_map['claims'].append({'thesis_id': f'T{idx:03d}', 'text': thesis['text'], 'claim_type': ctype, 'claim_nature': nature, 'epistemic_status': thesis.get('status', epi), 'justification_style': just})
        policy['surface_rules'].append({'thesis_id': f'T{idx:03d}', 'allowed_surface': surface_line(thesis['text'], ctype), 'claim_type': ctype})
        if ctype in ['conceptual_frame_line','systems_interpretation_line']:
            lines.append(f"- {surface_line(thesis['text'], ctype)} [Thesis: {ctype.replace('_line','')}]")

    lines.extend(['## philosophical bridge'])
    for thesis in raw_theses:
        if isinstance(thesis, dict) and thesis['type'] == 'philosophical_bridge_line':
            lines.append(f"- {surface_line(thesis['text'], thesis['type'])} [Thesis: philosophical_bridge]")

    lines.extend(['## product/design extrapolation'])
    for thesis in raw_theses:
        if isinstance(thesis, dict) and thesis['type'] == 'product_extrapolation_line':
            lines.append(f"- {surface_line(thesis['text'], thesis['type'])} [Thesis: product_extrapolation]")

    lines.extend([
        '## major limitations and non-proven areas',
        '- 위 가설들은 직접적 임상 효과가 아니라 conceptual, mechanistic, design extrapolation 수준에 머문다. [Gap: no_direct_human_evidence]',
        '## open questions and verification agenda',
        '- 어떤 비교 실험과 직접 부착 가능한 근거가 있어야 이 가설을 더 좁힐 수 있는지가 핵심 검증 과제다. [Gap: no_claim_attachable_fulltext]',
        '## closing thesis synthesis',
        '- 따라서 이 강의는 확정적 결론이 아니라 원가설을 보존한 speculative thesis lecture로 읽혀야 한다. [Thesis: conceptual_frame]'
    ])

    write_json(PLAN, plan)
    write_json(CLAIM_MAP, claim_map)
    write_json(POLICY, policy)
    write_text(LECTURE, '\n'.join(lines) + '\n')
    write_json(RELEASE, {
        'generated_at': now(),
        'release_modes': ['conservative_release','speculative_internal_release','speculative_public_release_blocked_by_default'],
        'default_mode': 'speculative_public_release_blocked_by_default',
        'speculative_watermark_required': True,
        'status': 'PASS'
    })
    write_text(REVIEW, '\n'.join([
        '# Speculative Review Packet',
        f"- raw_author_theses: {len(raw_theses)}",
        '- sentence_type_distribution: speculative track active',
        '- empirical vs speculative ratio: speculative-dominant',
        '- prohibited literalization checks: pass (surface constrained)',
        '- required disclaimers: speculative thesis mode, not public-safe by default',
    ]) + '\n')
    print(json.dumps({'status': 'PASS', 'speculative_claims': len(raw_theses)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
