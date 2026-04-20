#!/usr/bin/env python3
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INTAKE = ROOT / '01_intake'
YAML_PATH = INTAKE / 'topic_spec.yaml'
JSON_PATH = INTAKE / 'topic_spec_normalized.json'


def parse_simple_yaml(text: str):
    data = {}
    current_key = None
    list_keys = {
        'subclaims',
        'non_claims',
        'keywords_support',
        'keywords_counter'
    }
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line or line.lstrip().startswith('#'):
            continue
        if line.startswith('- '):
            if current_key is not None:
                if not isinstance(data.get(current_key), list):
                    data[current_key] = []
                data[current_key].append(line[2:].strip().strip('"'))
            continue
        if ':' in line:
            key, value = line.split(':', 1)
            key = key.strip()
            value = value.strip().strip('"')
            if key in list_keys:
                data[key] = []
                current_key = key
                continue
            data[key] = value
            current_key = None
    return data


def detect_thesis_type(data):
    main = (data.get('main_thesis', '') or data.get('topic', '')).lower()
    if 'than' in main or 'compared' in main or 'versus' in main or 'more advantageous' in main:
        return 'comparison_thesis'
    return 'mechanistic_thesis'


def normalize(data):
    thesis_type = detect_thesis_type(data)
    core_claim = data.get('main_thesis', '') or data.get('topic', '')
    if thesis_type == 'comparison_thesis':
        comparison_axis = 'format'
        comparator_a = 'micronized / particulate / powdered matrix'
        comparator_b = 'sheet-type matrix'
        required_bridges = [
            'format-dependent tissue interaction differences',
            'format-dependent degradation or exposure differences',
            'format-dependent cell recruitment / infiltration / remodeling differences'
        ]
        proxy_modules = [
            'fragment biology',
            'matrikine activity',
            'ECM-derived signaling plausibility'
        ]
        thesis_risk_flags = [
            'proxy_drift_risk',
            'weak_head_to_head_evidence_risk',
            'anti_aging_extension_risk'
        ]
        head_to_head_status = 'unknown'
        draft_mode = 'comparison_supported'
    else:
        comparison_axis = ''
        comparator_a = ''
        comparator_b = ''
        required_bridges = []
        proxy_modules = []
        thesis_risk_flags = []
        head_to_head_status = 'unknown'
        draft_mode = 'deep_thesis_builder'

    out = {
        'main_thesis': core_claim,
        'subclaims': data.get('subclaims', []) if isinstance(data.get('subclaims', []), list) else [],
        'non_claims': data.get('non_claims', []) if isinstance(data.get('non_claims', []), list) else [],
        'target_domain': data.get('target_domain', ''),
        'claim_scope': data.get('claim_scope', ''),
        'desired_implication': data.get('desired_implication', ''),
        'keywords_support': data.get('keywords_support', []) if isinstance(data.get('keywords_support', []), list) else [],
        'keywords_counter': data.get('keywords_counter', []) if isinstance(data.get('keywords_counter', []), list) else [],
        'source_topic': data.get('topic', ''),
        'mode': data.get('mode', 'deep_thesis_builder'),
        'thesis_type': thesis_type,
        'comparison_axis': comparison_axis,
        'comparator_A': comparator_a,
        'comparator_B': comparator_b,
        'primary_outcome_domain': 'regeneration' if thesis_type == 'comparison_thesis' else '',
        'secondary_outcome_domain': 'anti-aging' if thesis_type == 'comparison_thesis' else '',
        'core_claim': core_claim,
        'required_bridges': required_bridges,
        'proxy_modules': proxy_modules,
        'thesis_risk_flags': thesis_risk_flags,
        'head_to_head_status': head_to_head_status,
        'draft_mode': draft_mode
    }
    return out


def main():
    if not YAML_PATH.exists():
        print(f'missing input: {YAML_PATH}', file=sys.stderr)
        sys.exit(1)
    raw = YAML_PATH.read_text(encoding='utf-8')
    parsed = parse_simple_yaml(raw)
    normalized = normalize(parsed)
    JSON_PATH.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(normalized, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
