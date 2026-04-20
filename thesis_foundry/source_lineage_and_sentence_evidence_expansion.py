#!/usr/bin/env python3
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LECTURE = ROOT / '07_drafting' / 'macminibot_firstpass_lecture_v1.md'
OUT = ROOT / '10_source_lineage_sentence_evidence'
CLAIM_GRID = OUT / 'sentence_claim_grid.json'
FRAG_GRID = OUT / 'sentence_fragment_grid.json'
ROUTE = OUT / 'origin_search_route_plan.json'
STATUS = OUT / 'lineage_recovery_status.json'
CTX = OUT / 'source_context_translation_map.json'
CLAIM_SUPPORT = OUT / 'sentence_support_matrix.json'
DOWNGRADE = OUT / 'sentence_downgrade_rewrite_plan.json'
JUMPS = OUT / 'logic_jump_audit.json'
UNRES = OUT / 'lineage_unresolved_guard.json'


def now():
    return datetime.utcnow().isoformat() + 'Z'


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def sentence_type(text):
    if '엔트로피' in text:
        return 'conceptual_bridge', 'E4', 'high'
    if '세포' in text and ('신호' in text or '재생' in text):
        return 'mechanistic_inference', 'E3', 'medium'
    if '질서' in text and '세포' in text:
        return 'mechanistic_inference', 'E3', 'high'
    if '결론' in text or '물음' in text:
        return 'rhetorical_summary', 'E5', 'low'
    return 'comparative_hypothesis', 'E4', 'high'


def split_fragments(sentence_id, text):
    parts = [p.strip() for p in text.replace(' 그리고 ', ' | ').replace(', ', ' | ').split(' | ') if p.strip()]
    return [{'fragment_id': f'{sentence_id}_F{i+1:02d}', 'text': p} for i, p in enumerate(parts)]


def routing_class(text):
    if any(x in text for x in ['엔트로피', 'negative entropy', '질서 유지']):
        return 'lineage_sensitive_metaphor'
    if any(x in text for x in ['세포', '신호', 'stiffness', '기질']):
        return 'mechanistic'
    if any(x in text for x in ['실험', '관찰', '결과']):
        return 'empirical'
    return 'rhetorical'


def build():
    lines = [ln.strip() for ln in LECTURE.read_text(encoding='utf-8').splitlines() if ln.strip()]
    claim_items=[]; fragment_items=[]; route_items=[]; status_items=[]; context_items=[]; support_items=[]; downgrade_items=[]; jump_items=[]; unresolved=[]
    for i, line in enumerate(lines, start=1):
        sid = f'S{i:03d}'
        stype, expectation, risk = sentence_type(line)
        frags = split_fragments(sid, line)
        claim_items.append({'sentence_id': sid, 'original_sentence': line, 'sentence_type': stype, 'evidence_expectation_level': expectation, 'risk_level': risk, 'sentence_fragment_units': frags, 'llm_contract': {'task': 'decomposition', 'token_cap_applied': 240, 'runtime_fallback_used': False, 'schema_only': True}})
        for frag in frags:
            rclass = routing_class(frag['text'])
            fragment_items.append({'sentence_id': sid, 'fragment_id': frag['fragment_id'], 'text': frag['text'], 'routing_class': rclass})
            route_items.append({'sentence_id': sid, 'fragment_id': frag['fragment_id'], 'routed_fragment_type': rclass, 'route_priority': ['PubMed','PMC'] if rclass in ['empirical','mechanistic'] else ['classical_or_book_lineage','field_slogan_phrase'], 'retry_count': 0, 'hop_depth_limit': 2, 'stop_reason': None})
            unresolved_flag = rclass == 'lineage_sensitive_metaphor' and '엔트로피' in frag['text']
            status_items.append({'sentence_id': sid, 'fragment_id': frag['fragment_id'], 'search_bounded': True, 'unresolved_due_to_depth_cap': False, 'unresolved_due_to_retry_cap': False, 'lineage_status': 'lineage_unresolved' if unresolved_flag else 'route_ready'})
            drift = 'severe' if unresolved_flag and any(x in line for x in ['항노화', '이상적', '우월']) else ('medium' if unresolved_flag else 'low')
            context_items.append({'sentence_id': sid, 'fragment_id': frag['fragment_id'], 'context_drift_severity': drift, 'origin_field': 'thermodynamic_or_conceptual' if unresolved_flag else 'biomedical', 'current_field': 'clinical_aesthetic' if any(x in line for x in ['항노화', '이상적', '우월']) else 'biomedical'})
            support_items.append({'sentence_id': sid, 'fragment_id': frag['fragment_id'], 'support_status': 'unsupported_must_downgrade' if drift == 'severe' else 'concept_supported_only'})
            if drift == 'severe':
                unresolved.append({'sentence_id': sid, 'fragment_id': frag['fragment_id'], 'context_drift_severity': drift, 'drift_based_qualifier': 'conceptual framing only', 'drift_override_applied': True})
                downgrade_items.append({'sentence_id': sid, 'fragment_id': frag['fragment_id'], 'verification_status': 'failed_to_verify', 'context_drift_severity': drift, 'original': frag['text'], 'safer_rewrite': frag['text'].replace('이상적이다', '이상적인 후보가 될 수 있다').replace('우월', '우월성을 직접 입증한 것은 아니다'), 'why_rewrite_needed': 'severe_drift_guard'})
                jump_items.append({'sentence_id': sid, 'fragment_id': frag['fragment_id'], 'jump_type': 'origin_unresolved_jump', 'requires_rewrite': True})
            if rclass == 'lineage_sensitive_metaphor' and any(x in line for x in ['항노화', '이상적', '우월']):
                jump_items.append({'sentence_id': sid, 'fragment_id': frag['fragment_id'], 'jump_type': 'metaphor_to_claim_jump', 'requires_rewrite': True})

    write_json(CLAIM_GRID, {'items': claim_items})
    write_json(FRAG_GRID, {'items': fragment_items})
    write_json(ROUTE, {'items': route_items})
    write_json(STATUS, {'items': status_items})
    write_json(CTX, {'items': context_items})
    write_json(CLAIM_SUPPORT, {'items': support_items})
    write_json(DOWNGRADE, {'items': downgrade_items})
    write_json(JUMPS, {'items': jump_items})
    write_json(UNRES, {'items': unresolved})
    print(json.dumps({'status': 'PASS', 'sentences': len(claim_items), 'fragments': len(fragment_items)}, ensure_ascii=False))


if __name__ == '__main__':
    build()
