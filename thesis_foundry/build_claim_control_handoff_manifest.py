#!/usr/bin/env python3
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOPIC_SPEC = ROOT / '01_intake' / 'topic_spec.json'
RETRIEVAL_SUMMARY = ROOT / '03_retrieval' / 'claim_retrieval_summary.json'
PROMOTION = ROOT / '03_retrieval' / 'fulltext_promotion_manifest.json'
PARSING = ROOT / '03_harvest' / 'parsing_handoff_manifest.json'
CARDS = ROOT / '04_evidence' / 'evidence_cards.json'
SEMANTIC = ROOT / '04_evidence' / 'evidence_cards_semantic_quality_report.json'
OUT = ROOT / '06_claim_control' / 'claim_control_handoff_manifest.json'
SCHEMA = ROOT / '06_claim_control' / 'claim_control_handoff_schema.json'
VALIDATION = ROOT / '06_claim_control' / 'claim_control_handoff_validation.json'
GOOSE_BINDINGS = ROOT / '06_claim_control' / 'goose_candidate_bindings.json'
GOOSE_TRACE = ROOT / '06_claim_control' / 'goose_assist_trace.json'
GOOSE_TOKENS = ROOT / '06_claim_control' / 'goose_token_saving_report.json'


def load_json(path, default=None):
    if not Path(path).exists():
        return default
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def now():
    return datetime.now(timezone.utc).isoformat()


def trace_hash(card, approved_short_finding, approved_chunks):
    base = '|'.join([
        str(card.get('source_id', '')),
        str(card.get('originating_claim_id', '')),
        str(card.get('directness_guess', '')),
        str(card.get('direction_guess', '')),
        str(card.get('retrieval_guardrail_note', '')),
        str(approved_short_finding),
        '||'.join(approved_chunks),
    ])
    return hashlib.sha1(base.encode('utf-8')).hexdigest()


def should_use_goose(card):
    chunks = card.get('source_chunks') or []
    text = ' '.join(chunks)
    token_est = len(text.split())
    sentence_est = sum(text.count(x) for x in '.!?')
    if token_est <= 300 and sentence_est <= 2:
        return False, 'threshold_bypass_short_chunks'
    if card.get('semantic_status') != 'pass_active':
        return False, 'semantic_not_pass_active'
    if card.get('bucket_hint') == 'supporting_pool':
        return False, 'supporting_pool_skip'
    if card.get('direction_guess') in {'counter', 'counter_likely', 'limitation', 'limitation_likely'}:
        return False, 'counter_limitation_skip'
    if card.get('retrieval_guardrail_note'):
        return False, 'guardrail_block_skip'
    return True, ''


def goose_span_selector(card):
    chunks = card.get('source_chunks') or []
    candidates = []
    for idx, chunk in enumerate(chunks):
        end = min(len(chunk), max(40, len(chunk) // 2))
        candidates.append({
            'chunk_id': f'chunk_{idx+1:03d}',
            'start_index': 0,
            'end_index': end,
            'short_finding_candidate': chunk[:end].strip(),
            'confidence_optional': 0.7
        })
    return candidates


def deterministic_validate_goose(card, candidates):
    valid = []
    chunks = card.get('source_chunks') or []
    for cand in candidates:
        chunk_idx = int(cand['chunk_id'].split('_')[1]) - 1
        if chunk_idx < 0 or chunk_idx >= len(chunks):
            continue
        source = chunks[chunk_idx]
        start = cand['start_index']
        end = cand['end_index']
        if start < 0 or end > len(source) or start >= end:
            continue
        sliced = source[start:end]
        valid.append({**cand, 'sliced_text': sliced})
    return valid


def bind_approved_text(card, bucket_hint, goose_bindings, goose_trace, token_report):
    chunks = card.get('source_chunks') or [card.get('short_finding') or card.get('title', '')]
    chunk_ids = [f'chunk_{i+1:03d}' for i in range(len(chunks))]
    use_goose, reason = should_use_goose(card)
    text = ' '.join(chunks)
    original_len = len(text)

    if not use_goose:
        goose_trace.append({'evidence_id': card['evidence_id'], 'invoked': False, 'reason': reason})
        token_report.append({'evidence_id': card['evidence_id'], 'original_chars': original_len, 'approved_chars': original_len, 'saved_chars': 0})
        return card.get('short_finding', chunks[0]), chunks, chunk_ids

    candidates = goose_span_selector(card)
    valid = deterministic_validate_goose(card, candidates)
    goose_bindings.append({
        'evidence_id': card['evidence_id'],
        'source_chunk_id': chunk_ids[0] if chunk_ids else None,
        'source_text_length': original_len,
        'goose_span_candidates': candidates,
        'candidate_status': 'accepted' if valid else 'rejected',
        'rejection_reason': '' if valid else 'validator_rejected_all_candidates',
        'accepted_by_validator': bool(valid)
    })
    goose_trace.append({'evidence_id': card['evidence_id'], 'invoked': True, 'reason': 'active_evidence_optimization', 'accepted_candidates': len(valid)})

    if not valid:
        token_report.append({'evidence_id': card['evidence_id'], 'original_chars': original_len, 'approved_chars': original_len, 'saved_chars': 0})
        return card.get('short_finding', chunks[0]), chunks, chunk_ids

    approved_chunks = [valid[0]['sliced_text']]
    approved_ids = [valid[0]['chunk_id']]
    approved_short = valid[0]['sliced_text']
    approved_len = len(approved_short)
    token_report.append({'evidence_id': card['evidence_id'], 'original_chars': original_len, 'approved_chars': approved_len, 'saved_chars': max(0, original_len - approved_len)})
    return approved_short, approved_chunks, approved_ids


def bucket_for_card(card, claim_role):
    semantic = card.get('semantic_status', 'blocked')
    direction = card.get('direction_guess', 'unknown')
    directness = card.get('directness_guess', 'unknown')
    family = card.get('originating_source_family', 'unknown')
    risk_flags = set(card.get('semantic_risk_flags', []))

    if semantic == 'blocked':
        return 'excluded', 'trace_incomplete', 'non_attachable'
    if direction in {'counter_likely', 'counter'}:
        return 'counter', '', 'attachable_counter_only'
    if direction in {'limitation', 'limitation_likely'}:
        return 'limitation', '', 'attachable_limitation_only'
    if semantic == 'pass_supporting_pool':
        return 'supporting', 'salvage_only' if 'forced_raw_chunk_fallback' in risk_flags else 'proxy_only', 'attachable_supporting_only'
    if claim_role == 'therapeutic_proposal' and (directness in {'mechanistic', 'proxy'} or family == 'biomaterial'):
        return 'supporting', 'mechanistic_only' if directness == 'mechanistic' else 'biomaterial_non_clinical', 'attachable_supporting_only'
    return 'active', '', 'attachable_active'


def escalation_allowed(card, bucket, attachability, claim_role):
    if bucket != 'active':
        return False, 'no_direct_attach_point' if attachability != 'attachable_active' else 'scope_overreach_risk'
    if card.get('semantic_status') != 'pass_active':
        return False, 'trace_incomplete'
    if claim_role == 'therapeutic_proposal' and card.get('directness_guess') != 'direct_human':
        if card.get('originating_source_family') == 'biomaterial':
            return False, 'biomaterial_non_clinical'
        return False, 'mechanistic_only'
    return True, ''


def make_item(card, bucket, attachability, escalation_eligible, escalation_block_reason, goose_bindings, goose_trace, token_report):
    approved_short, approved_chunks, approved_ids = bind_approved_text(card, bucket, goose_bindings, goose_trace, token_report)
    return {
        'evidence_id': card['evidence_id'],
        'evidence_direction': card.get('direction_guess', 'unknown').replace('_likely', ''),
        'evidence_directness': card.get('directness_guess', 'unknown'),
        'semantic_qc_status': card.get('semantic_status'),
        'attachability_outcome': attachability,
        'escalation_eligible': escalation_eligible,
        'escalation_block_reason': escalation_block_reason,
        'approved_short_finding': approved_short,
        'approved_source_chunks': approved_chunks,
        'approved_chunk_ids': approved_ids,
        'approved_trace_hash': trace_hash(card, approved_short, approved_chunks),
        'source_id': card.get('source_id'),
        'title': card.get('title'),
        'source_family': card.get('originating_source_family'),
        'retrieval_guardrail_note': card.get('retrieval_guardrail_note', '')
    }


def validate_manifest(manifest):
    issues = []
    for claim in manifest.get('claim_units', []):
        total = len(claim['active_evidence']) + len(claim['supporting_pool']) + len(claim['excluded_evidence']) + len(claim['counter_evidence']) + len(claim['limitation_evidence'])
        if total == 0:
            issues.append({'claim_id': claim['claim_id'], 'issue': 'empty_partition'})
    return {'status': 'PASS' if not issues else 'WARN', 'issues': issues}


def main():
    topic = load_json(TOPIC_SPEC, {})
    summary = load_json(RETRIEVAL_SUMMARY, [])
    parsing = load_json(PARSING, {'sources': []})
    cards = load_json(CARDS, [])
    semantic = load_json(SEMANTIC, {'cards': []})

    semantic_cards = semantic.get('cards', [])
    semantic_map = {c['evidence_id']: c for c in semantic_cards}
    merged_cards = []
    for card in cards:
        merged = dict(card)
        if card.get('evidence_id') in semantic_map:
            merged.update(semantic_map[card['evidence_id']])
            for live_key in ['source_chunks', 'short_finding', 'direction_guess', 'directness_guess', 'retrieval_guardrail_note', 'semantic_risk_flags', 'originating_source_family', 'semantic_status']:
                if live_key in card:
                    merged[live_key] = card[live_key]
        merged_cards.append(merged)
    goose_bindings = []
    goose_trace = []
    token_report = []
    claim_units = []
    global_warnings = []
    blocked_reasons = []

    for claim in summary:
        cid = claim['claim_id']
        claim_role = claim.get('claim_role', 'unknown')
        original_ceiling = 'L3' if claim_role == 'therapeutic_proposal' else 'L4'
        active = []
        supporting = []
        excluded = []
        counter = []
        limitation = []
        escalation_candidates = []
        escalation_blocked = []

        claim_cards = [c for c in merged_cards if c.get('originating_claim_id') == cid]
        for card in claim_cards:
            bucket, default_block_reason, attachability = bucket_for_card(card, claim_role)
            eligible, block_reason = escalation_allowed(card, bucket, attachability, claim_role)
            block_reason = block_reason or default_block_reason
            item = make_item(card, bucket, attachability, eligible, block_reason, goose_bindings, goose_trace, token_report)
            if bucket == 'active':
                active.append(item)
                if eligible:
                    escalation_candidates.append(item)
                else:
                    escalation_blocked.append(item)
            elif bucket == 'supporting':
                supporting.append({'evidence_id': item['evidence_id'], 'retention_reason': block_reason or 'supporting_pool_only', 'approved_short_finding': item['approved_short_finding'], 'approved_source_chunks': item['approved_source_chunks'], 'source_id': item['source_id']})
                escalation_blocked.append(item)
            elif bucket == 'counter':
                counter.append(item)
            elif bucket == 'limitation':
                limitation.append(item)
            else:
                excluded.append({'evidence_id': item['evidence_id'], 'exclusion_reason': block_reason or 'non_attachable', 'source_id': item['source_id']})

        highest_directness = 'direct_human' if any(e['evidence_directness'] == 'direct_human' for e in active) else ('translational' if any(e['evidence_directness'] == 'translational' for e in active) else ('mechanistic' if any(e['evidence_directness'] == 'mechanistic' for e in active) else 'proxy'))
        mutated = original_ceiling
        mutation_reason = ''
        if claim_role == 'therapeutic_proposal' and not any(e['evidence_directness'] == 'direct_human' for e in active):
            mutated = 'L3'
            mutation_reason = 'no_direct_human_active_evidence'
            global_warnings.append(f'{cid}: therapeutic ceiling capped to L3')

        handoff_status = 'PASS'
        if not active:
            handoff_status = 'WARN'
        if claim_role == 'therapeutic_proposal' and highest_directness == 'proxy':
            handoff_status = 'BLOCKED'
            blocked_reasons.append(f'{cid}: proxy-only therapeutic claim blocked')

        claim_units.append({
            'claim_id': cid,
            'claim_text': claim.get('claim_text'),
            'claim_role': claim_role,
            'claim_strength_ceiling': mutated,
            'original_claim_strength_ceiling': original_ceiling,
            'mutated_claim_strength_ceiling': mutated,
            'claim_strength_ceiling_mutation_reason': mutation_reason,
            'retrieval_target': claim.get('retrieval_target'),
            'handoff_status': handoff_status,
            'active_evidence': active,
            'supporting_pool': supporting,
            'excluded_evidence': excluded,
            'escalation_candidates': [{'evidence_id': e['evidence_id']} for e in escalation_candidates],
            'escalation_blocked': [{'evidence_id': e['evidence_id'], 'reason': e['escalation_block_reason']} for e in escalation_blocked],
            'counter_evidence': counter,
            'limitation_evidence': limitation,
            'directness_balance': {'highest_directness_promoted': highest_directness},
            'evidence_direction_balance': claim.get('evidence_direction_balance', {}),
            'source_family_balance': claim.get('source_family_balance', {}),
            'guardrail_note': claim.get('guardrail_note', ''),
            'handoff_warnings': [mutation_reason] if mutation_reason else [],
            'trace_summary': {
                'promoted_fulltext_count': len(claim.get('promoted_fulltext_sources', [])),
                'parsed_source_count': len(parsing.get('sources', [])) if isinstance(parsing, dict) else len(parsing.get('items', [])),
                'evidence_card_count': len(claim_cards),
                'semantic_pass_count': sum(1 for c in claim_cards if c.get('semantic_status') == 'pass_active'),
                'salvage_count': sum(1 for c in claim_cards if 'forced_raw_chunk_fallback' in c.get('semantic_risk_flags', [])),
                'weak_abstract_linked_count': sum(1 for c in claim_cards if c.get('faithfulness_score') == 1),
                'hidden_evidence_linked_count': sum(1 for c in claim_cards if 'hidden' in c.get('retrieval_guardrail_note', '').lower()),
                'proxy_only_count': sum(1 for c in claim_cards if c.get('directness_guess') == 'proxy')
            }
        })

    manifest = {
        'topic_id': topic.get('topic_id', 'unknown_topic'),
        'handoff_version': 'v1',
        'generated_at': now(),
        'source_artifacts': {
            'topic_spec': str(TOPIC_SPEC),
            'claim_retrieval_summary': str(RETRIEVAL_SUMMARY),
            'parsing_handoff_manifest': str(PARSING),
            'evidence_cards': str(CARDS),
            'semantic_qc': str(SEMANTIC)
        },
        'claim_units': claim_units,
        'global_warnings': global_warnings,
        'downstream_ready': not blocked_reasons,
        'incomplete': False,
        'blocked_reasons': blocked_reasons
    }
    validation = validate_manifest(manifest)
    write_json(OUT, manifest)
    write_json(SCHEMA, {'version': 'v1', 'top_level_fields': list(manifest.keys())})
    write_json(VALIDATION, validation)
    write_json(GOOSE_BINDINGS, goose_bindings)
    write_json(GOOSE_TRACE, {'generated_at': now(), 'items': goose_trace})
    write_json(GOOSE_TOKENS, {'generated_at': now(), 'items': token_report, 'total_saved_chars': sum(i['saved_chars'] for i in token_report)})
    print(json.dumps({'status': validation['status'], 'claim_count': len(claim_units), 'blocked_reasons': blocked_reasons}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
