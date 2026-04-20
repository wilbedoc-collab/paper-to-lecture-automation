#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAP = ROOT / '07_drafting' / 'macminibot_firstpass_sentence_map.json'
OUT1 = ROOT / '07_drafting' / 'source_sentence_expansion_map.json'
OUT2 = ROOT / '03_retrieval' / 'expansion_axis_query_pack.json'
GENERIC = ROOT / 'generic_core_config.json'
DOMAIN_PACK = ROOT / 'domain_pack.json'


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def triage_class(item):
    if item['claim_nature'] in ['philosophical', 'rhetorical', 'conceptual']:
        return 'Conceptual_Bridge'
    return 'Empirical_Expandable'


def load_domain_pack():
    if not DOMAIN_PACK.exists():
        return None
    return json.loads(DOMAIN_PACK.read_text(encoding='utf-8'))


def seeds_for(item, domain_pack, fallback_axes):
    text = item['sentence_text']
    triage = triage_class(item)
    if triage == 'Conceptual_Bridge':
        return (['frame_only'] if item['claim_nature'] == 'conceptual' else []), False, None

    patterns = (domain_pack or {}).get('seed_patterns', {}) if isinstance(domain_pack, dict) else {}
    seeds = []
    for seed, pats in patterns.items():
        if any(p in text for p in pats):
            seeds.append(seed)

    if seeds:
        return list(dict.fromkeys(seeds))[:5], False, None

    if any(k in text for k in ['구조', '배열', '관계', '층위']):
        return ['structural_hierarchy'], True, 'structural_hierarchy'
    if any(k in text for k in ['비교', '대비', '차이']):
        return ['comparative_contrast'], True, 'comparative_contrast'
    if any(k in text for k in ['이후', '먼저', '나중', '과정']):
        return ['temporal_sequence'], True, 'temporal_sequence'
    return ['causal_mechanism'], True, 'causal_mechanism'


def axis_from_seed(sentence_id, seed, idx):
    mapping = {
        'structural_order': ('structural_cue', '세포가 읽는 3D 구조/배열 신호는 무엇인가', 'mechanistic_only'),
        'cell_environment_relation': ('tissue_response', '세포와 주변 환경의 관계는 어떻게 재조정되는가', 'mechanistic_only'),
        'mechanotransduction': ('mechanical_cue', '세포가 이를 기계 신호로 읽는가', 'mechanistic_only'),
        'biochemical_signaling': ('biochemical_cue', '어떤 리간드/신호 축이 연결되는가', 'mechanistic_only'),
        'receptor_sensor_axis': ('receptor_sensor', '세포가 이를 어떤 receptor/sensor axis로 읽는가', 'mechanistic_only'),
        'phenotype_output': ('cellular_response', '세포 부착/형태/이동 반응으로 이어지는가', 'mechanistic_only'),
        'frame_only': ('frame_only', '이 문장을 개념 프레임으로만 유지하려면 무엇이 필요한가', 'conceptual_only'),
        'causal_mechanism': ('structural_cue', '이 주장의 핵심 인과 연결은 무엇인가', 'review_level'),
        'structural_hierarchy': ('structural_cue', '이 문장은 부분-전체 또는 층위 관계를 어떻게 전개하는가', 'review_level'),
        'comparative_contrast': ('limitation_axis', '무엇과 무엇을 대비해 의미를 세우는가', 'review_level'),
        'temporal_sequence': ('limitation_axis', '어떤 선후 관계나 progression이 암시되는가', 'review_level'),
    }
    axis_type, question, scope = mapping[seed]
    return {
        'axis_id': f'{sentence_id}_A{idx:02d}',
        'parent_sentence_id': sentence_id,
        'axis_type': axis_type,
        'axis_question': question,
        'axis_priority': idx,
        'axis_search_terms': [seed, question],
        'axis_expected_scope': scope,
    }


def main():
    items = json.loads(MAP.read_text(encoding='utf-8'))
    generic = json.loads(GENERIC.read_text(encoding='utf-8'))
    domain_pack = load_domain_pack()

    selected = items[:5]
    sent_map = []
    query_items = []

    for item in selected:
        triage = triage_class(item)
        seeds, fallback_used, fallback_selected = seeds_for(item, domain_pack, generic['fallback_axes_builtin'])
        axes = [axis_from_seed(item['sentence_id'], seed, i + 1) for i, seed in enumerate(seeds)]
        core_entity = item['sentence_text'].split(',')[0].strip()
        sent_map.append({
            'sentence_id': item['sentence_id'],
            'sentence_text': item['sentence_text'],
            'sentence_role': item.get('sentence_role'),
            'claim_nature': item['claim_nature'],
            'epistemic_status': item['epistemic_status'],
            'expansion_eligibility': triage != 'Conceptual_Bridge' or item['claim_nature'] == 'conceptual',
            'core_entity': core_entity,
            'triage_class': triage,
            'expansion_seed_detected': bool(seeds),
            'seed_type': seeds,
            'fallback_mode_used': fallback_used,
            'fallback_axis_selected': fallback_selected,
            'fallback_axis_reason': 'domain_pack_seed_mapping_failed' if fallback_used else None,
            'axes': axes,
        })
        for axis in axes:
            query_items.append({
                'axis_id': axis['axis_id'],
                'parent_sentence_id': axis['parent_sentence_id'],
                'axis_type': axis['axis_type'],
                'query_families': ['direct_support', 'indirect_support', 'limitation', 'counter', 'gap'],
                'axis_search_terms': axis['axis_search_terms']
            })

    write_json(OUT1, {'items': sent_map})
    write_json(OUT2, {'items': query_items})
    print(json.dumps({'status': 'PASS', 'sentences': len(sent_map), 'axes': len(query_items)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
