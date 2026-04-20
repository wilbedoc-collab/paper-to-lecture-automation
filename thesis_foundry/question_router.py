#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INTAKE = ROOT / '01_intake' / 'topic_spec.yaml'
OUT = ROOT / '00_router' / 'question_router_output.json'


def parse_topic(path: Path):
    text = path.read_text(encoding='utf-8')
    for line in text.splitlines():
        if line.startswith('topic:'):
            return line.split(':', 1)[1].strip().strip('"')
    return ''


def classify(question: str):
    q = question.lower()
    primary = 'general_thesis'
    secondary = None
    tags = []
    comparator_a = ''
    comparator_b = ''
    claim_focus = 'general'
    risk_flags = []

    if any(x in q for x in ['보다', 'versus', 'vs', '더 유리', '더 나은', 'better than', 'more advantageous']):
        primary = 'comparison_thesis'
        secondary = 'mechanistic_thesis'
        tags.extend(['comparison', 'format_difference'])
        comparator_a = 'micronized / particulate / powdered matrix'
        comparator_b = 'sheet-type matrix'
        claim_focus = 'comparison'
        risk_flags.extend(['superiority_risk', 'proxy_drift_risk'])
    elif any(x in q for x in ['기전', 'mechanism', 'signaling', 'pathway', '활성']) :
        primary = 'mechanistic_thesis'
    elif any(x in q for x in ['임상', 'clinical', '효과', 'efficacy', '주름 개선']):
        primary = 'clinical_efficacy_thesis'
    elif any(x in q for x in ['위험', '염증', '섬유화', 'fibrosis', 'granuloma', 'adverse']):
        primary = 'safety_risk_thesis'
    elif any(x in q for x in ['트렌드', '경향', '흐름', 'trend']):
        primary = 'trend_mapping_question'
    elif any(x in q for x in ['탐색', '방향', '무엇이 있', '알고 싶']):
        primary = 'exploratory_question'

    if 'anti-aging' in q or '항노화' in q:
        tags.append('anti-aging')
        risk_flags.append('anti_aging_extension_risk')
    if '재생' in q or 'regeneration' in q:
        tags.append('regeneration')

    return {
        'normalized_question': question,
        'primary_question_type': primary,
        'secondary_question_type': secondary,
        'tertiary_tags': tags,
        'core_target': claim_focus,
        'comparator_A': comparator_a,
        'comparator_B': comparator_b,
        'primary_domain': 'regeneration' if 'regeneration' in tags or '재생' in question else '',
        'secondary_domain': 'anti-aging' if 'anti-aging' in tags else '',
        'claim_focus': claim_focus,
        'risk_flags': risk_flags
    }


def main():
    question = parse_topic(INTAKE)
    out = classify(question)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
