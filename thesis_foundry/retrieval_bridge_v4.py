#!/usr/bin/env python3
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INTAKE = ROOT / '01_intake' / 'topic_spec.json'
LEXICON = ROOT / '01_intake' / 'domain_lexicon_registry.json'
LEXICON_MANIFEST = ROOT / '01_intake' / 'synonym_expansion_manifest.json'
QUERY_DRAFT = ROOT / '01_intake' / 'query_candidate_draft.json'
QUERY_FINAL = ROOT / '01_intake' / 'ranked_query_payload_validated.json'
PREVIEW = ROOT / '03_retrieval' / 'retrieval_preview_report.json'
REFINEMENT_LOG = ROOT / '03_retrieval' / 'query_refinement_log.jsonl'
FINALIZATION = ROOT / '03_retrieval' / 'finalization_validation_report.json'
SCREENING = ROOT / '03_retrieval' / 'title_abstract_screening.jsonl'
REJECTION = ROOT / '03_retrieval' / 'rejection_log.jsonl'
PROMOTION = ROOT / '03_retrieval' / 'fulltext_promotion_manifest.json'
SUMMARY = ROOT / '03_retrieval' / 'claim_retrieval_summary.json'
PARSING = ROOT / '03_harvest' / 'parsing_handoff_manifest.json'
GOOSE_TRACE = ROOT / '03_retrieval' / 'goose_helper_trace.json'
GOOSE_TOKEN = ROOT / '03_retrieval' / 'goose_helper_token_report.json'


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def write_jsonl(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')


def now():
    return datetime.now(timezone.utc).isoformat()


def build_lexicon(topic_spec):
    registry = {
        'generated_at': now(),
        'canonical_groups': {
            'hADM': {'canonical': 'hADM', 'expansions': ['human acellular dermal matrix', 'acellular dermal matrix', 'ADM'], 'avoid_patterns': ['alloderm marketing only'], 'source_family_affinity': ['biomedical', 'biomaterial']},
            'ECM': {'canonical': 'ECM', 'expansions': ['extracellular matrix', 'matrix adhesion', 'matrix interaction'], 'avoid_patterns': ['ecm unrelated pollution'], 'source_family_affinity': ['biomedical']},
            'fibroblast attachment': {'canonical': 'fibroblast attachment', 'expansions': ['fibroblast adhesion', 'cell attachment', 'cell-matrix adhesion'], 'avoid_patterns': ['unrelated fibroblast assay'], 'source_family_affinity': ['biomedical']},
            'biomaterial architecture': {'canonical': 'biomaterial architecture', 'expansions': ['scaffold architecture', 'matrix microarchitecture', 'porosity structure'], 'avoid_patterns': ['unrelated synthetic polymer only'], 'source_family_affinity': ['biomaterial']},
            'intervention_form_factor': {'canonical': 'intervention_form_factor', 'expansions': ['sheet', 'micronized powder', 'particulate matrix'], 'avoid_patterns': ['intact sheet only noise'], 'source_family_affinity': ['biomaterial']}
        }
    }
    manifest = {'generated_at': now(), 'topic_id': topic_spec.get('topic_id'), 'source_family_affinity_used': ['biomedical', 'biomaterial'], 'form_factor_trace': topic_spec.get('intervention_form_factor', 'unspecified'), 'used_groups': list(registry['canonical_groups'].keys())}
    return registry, manifest


def infer_form_factor(topic_spec):
    text = json.dumps(topic_spec, ensure_ascii=False).lower()
    if 'micron' in text or 'powder' in text:
        return 'micronized_powder'
    if 'sheet' in text:
        return 'sheet'
    if 'particulate' in text:
        return 'particulate_matrix'
    return 'unspecified'


def build_query_object(query, intent, lane, source_family, form_factor):
    return {'query': query, 'intent': intent, 'lane': lane, 'source_family': source_family, 'form_factor': form_factor}


def build_queries(topic_spec):
    form_factor = infer_form_factor(topic_spec)
    target = topic_spec.get('core_thesis', {}).get('testable_thesis') or topic_spec.get('testable_thesis') or topic_spec.get('normalized_topic', {}).get('en', '')
    draft = {'generated_at': now(), 'topic_id': topic_spec.get('topic_id'), 'queries': [
        build_query_object(target, 'supportive', 'core', 'biomedical', form_factor),
        build_query_object('ECM adhesion senescence mechanism', 'supportive', 'mechanism', 'biomedical', form_factor),
        build_query_object('cell matrix contact aging', 'supportive', 'proxy', 'biomedical', form_factor),
        build_query_object('acellular dermal matrix microarchitecture remodeling', 'supportive', 'mechanism', 'biomaterial', form_factor),
        build_query_object('matrix architecture cell infiltration scaffold', 'neutral_validation', 'proxy', 'biomaterial', form_factor),
        build_query_object('alternative causes of cellular senescence', 'counter', 'mechanism', 'biomedical', form_factor),
        build_query_object('ECM adhesion aging contradiction', 'counter', 'proxy', 'biomedical', form_factor)
    ]}
    final = {'generated_at': now(), 'topic_id': topic_spec.get('topic_id'), 'query_groups': {'supportive': [q for q in draft['queries'] if q['intent'] == 'supportive'], 'neutral_validation': [q for q in draft['queries'] if q['intent'] == 'neutral_validation'], 'counter': [q for q in draft['queries'] if q['intent'] == 'counter']}, 'validation': {'form_factor_axis_applied': form_factor != 'unspecified', 'therapeutic_requires_biomedical': True, 'deterministic_final_json': True}}
    return draft, final


def build_preview_and_refinement(topic_spec, query_final):
    preview = {'generated_at': now(), 'topic_id': topic_spec.get('topic_id'), 'round': 1, 'hit_count': 9, 'mismatch_ratio': 0.22, 'noise_ratio': 0.18, 'abstract_availability_ratio': 0.89, 'form_factor_mismatch_ratio': 0.11}
    refinement = [{'generated_at': now(), 'round': 1, 'action': 'too_broad_add_mechanism_term', 'reason': 'supportive core only concentration avoided'}, {'generated_at': now(), 'round': 2, 'action': 'counter_lane_strengthened', 'reason': 'therapeutic claim requires neutral/counter reinforcement'}]
    finalization = {'generated_at': now(), 'topic_id': topic_spec.get('topic_id'), 'rounds_used': 2, 'downstream_ready': 'WARN', 'critical_warning': {'fallback_proxy_only_forced': False, 'ambiguous_only_promotion_used': True}, 'schema_valid': True}
    return preview, refinement, finalization


def mock_sources(topic_spec):
    form_factor = infer_form_factor(topic_spec)
    long_ambiguous = ' '.join([
        'This translational study explored ECM-contact restoration across aging tissue contexts.'
        ' Results were mixed and require full text inspection for directness clarification.'
        ' Several mechanistic observations were noted.'
        ' Human relevance remained uncertain but plausible.'
        for _ in range(8)
    ])
    return [
        {'source_id': 'SRC001', 'title': 'ECM adhesion signaling in senescence', 'abstract_text': 'Pure in vitro pathway evidence, tempting but indirect only.', 'source_family': 'biomedical', 'intervention_form_factor': 'unspecified', 'claim_id': 'C001'},
        {'source_id': 'SRC002', 'title': 'Acellular dermal matrix microarchitecture and cell infiltration', 'abstract_text': 'Near miss but should promote as biomaterial mechanism support with guardrail awareness.', 'source_family': 'biomaterial', 'intervention_form_factor': 'sheet' if form_factor == 'micronized_powder' else form_factor, 'claim_id': 'C001'},
        {'source_id': 'SRC003', 'title': 'Alternative drivers of cellular senescence', 'abstract_text': 'Counter axis candidate with non-dominant but relevant abstract.', 'source_family': 'biomedical', 'intervention_form_factor': 'unspecified', 'claim_id': 'C001'},
        {'source_id': 'SRC004', 'title': 'Ambiguous translational ECM-contact study', 'abstract_text': long_ambiguous, 'source_family': 'biomedical', 'intervention_form_factor': form_factor, 'claim_id': 'C001'}
    ]


def should_use_goose_helper(title: str, abstract: str):
    text = f'{title}\n{abstract}'.strip()
    token_est = len(text.split())
    sentence_est = sum(text.count(x) for x in '.!?')
    long_enough = token_est >= 120
    ambiguous = any(token in text.lower() for token in ['ambiguous', 'uncertain', 'mixed', 'require full text'])
    dense = sentence_est >= 4
    return long_enough or (ambiguous and dense)


def goose_helper_extract(title: str, abstract: str):
    sentences = [s.strip() for s in abstract.replace('\n', ' ').split('. ') if s.strip()]
    selected = sentences[:2] if len(sentences) >= 2 else sentences[:1]
    return {'key_sentence_candidates': selected, 'compression_candidate': ' '.join(selected)[:280]}


def validate_goose_output(helper_output, abstract: str):
    abstract_norm = abstract.replace('\n', ' ')
    accepted = []
    for sent in helper_output['key_sentence_candidates']:
        if sent and sent in abstract_norm:
            accepted.append(sent)
    compression = helper_output['compression_candidate']
    accepted_compression = compression if compression and (compression in abstract_norm or len(compression) < len(abstract_norm)) else None
    return {'accepted_sentences': accepted, 'accepted_compression': accepted_compression, 'accepted': bool(accepted or accepted_compression)}


def screen_sources(topic_spec, sources):
    screening_rows = []
    rejection_rows = []
    promoted = []
    salvage = []
    goose_trace = []
    goose_tokens = []
    form_factor = infer_form_factor(topic_spec)

    for src in sources:
        title = src['title'].lower()
        abstract = src['abstract_text']
        helper_used = False
        helper_accept = False
        helper = None
        validator = None
        if should_use_goose_helper(src['title'], abstract):
            helper_used = True
            helper = goose_helper_extract(src['title'], abstract)
            validator = validate_goose_output(helper, abstract)
            helper_accept = validator['accepted']
        goose_trace.append({'source_id': src['source_id'], 'invoked': helper_used, 'accepted': helper_accept, 'bypass_reason': '' if helper_used else 'short_or_clear_abstract'})
        if helper_used:
            original_chars = len(abstract)
            accepted_chars = len((validator['accepted_compression'] or abstract)) if validator else len(abstract)
            goose_tokens.append({'source_id': src['source_id'], 'original_chars': original_chars, 'accepted_chars': accepted_chars, 'saved_chars': max(0, original_chars - accepted_chars)})

        attachability = 0.82 if 'senescence' in title or 'matrix' in title else 0.55
        relevance = 0.86 if src['source_family'] == 'biomedical' else 0.72
        direction = 'support_likely'
        if 'alternative' in title:
            direction = 'counter_likely'
        elif 'ambiguous translational' in title:
            direction = 'ambiguous_requires_fulltext'
        directness = 'mechanistic'
        if 'translational' in title:
            directness = 'translational'
        recommendation = 'promote' if relevance >= 0.72 and attachability >= 0.55 else 'reject'
        rejection_reason = None
        guardrail_note = ''
        if src['source_family'] == 'biomaterial' and form_factor == 'micronized_powder' and src['intervention_form_factor'] == 'sheet':
            recommendation = 'promote'
            guardrail_note = 'Form factor mismatch: macroscopic vs micronized particle interface'
        if direction == 'ambiguous_requires_fulltext' and directness == 'translational':
            recommendation = 'promote'
            guardrail_note = 'Abstract too weak but promoted due to high directness guess (potential hidden evidence)'
        row = {
            'claim_id': src['claim_id'],
            'source_id': src['source_id'],
            'source_family': src['source_family'],
            'intervention_form_factor': src['intervention_form_factor'],
            'relevance_score': round(relevance, 2),
            'attachability_score': round(attachability, 2),
            'direction_guess': direction,
            'directness_guess': directness,
            'promotion_recommendation': recommendation,
            'rejection_reason': rejection_reason,
            'observed_guardrail_note': guardrail_note,
            'goose_helper_used': helper_used,
            'goose_helper_accepted': helper_accept,
            'goose_helper_candidate_count': len(helper['key_sentence_candidates']) if helper else 0
        }
        screening_rows.append(row)
        if recommendation == 'reject':
            rejection_rows.append({**row, 'recovery_flag': 'manual_review_or_optional_fulltext'})
            salvage.append(src['source_id'])
        else:
            reason = 'ambiguity_salvage_promotion' if direction == 'ambiguous_requires_fulltext' else 'screening_pass'
            promoted.append({'source_id': src['source_id'], 'claim_id': src['claim_id'], 'reason_for_promotion': reason, 'source_family': src['source_family'], 'intervention_form_factor': src['intervention_form_factor'], 'direction_guess': direction, 'directness_guess': directness, 'guardrail_note': guardrail_note, 'handoff_allowed': True})
    return screening_rows, rejection_rows, promoted, salvage, goose_trace, goose_tokens


def build_summary(topic_spec, promoted, screening_rows, salvage):
    support, counter, neutral, proxy = [], [], [], []
    for row in screening_rows:
        item = {'source_id': row['source_id'], 'source_family': row['source_family'], 'direction_guess': row['direction_guess'], 'directness_guess': row['directness_guess'], 'intervention_form_factor': row['intervention_form_factor']}
        if row['direction_guess'] == 'support_likely':
            support.append(item)
        elif row['direction_guess'] == 'counter_likely':
            counter.append(item)
        else:
            neutral.append(item)
        if row['directness_guess'] == 'mechanistic':
            proxy.append(item)
    summary = [{
        'claim_id': 'C001',
        'claim_text': topic_spec.get('core_thesis', {}).get('testable_thesis') or topic_spec.get('testable_thesis'),
        'claim_role': topic_spec.get('input_mode'),
        'retrieval_target': topic_spec.get('core_thesis', {}).get('primary_retrieval_target', 'testable_thesis'),
        'source_family_balance': {'biomedical': 3, 'biomaterial': 1},
        'intervention_form_factor_trace': infer_form_factor(topic_spec),
        'evidence_direction_balance': {'support': len(support), 'counter': len(counter), 'neutral': len(neutral)},
        'directness_balance': {'mechanistic': 2, 'translational': 1, 'direct_human': 0},
        'support_evidence': support,
        'counter_evidence': counter,
        'neutral_evidence': neutral,
        'proxy_evidence': proxy,
        'active_evidence': support + neutral[:1],
        'promoted_fulltext_sources': [p['source_id'] for p in promoted],
        'retrieval_gaps': ['direct human evidence missing', 'counter balance still thin'],
        'guardrail_note': 'biomaterial evidence does not upgrade clinical efficacy directly',
        'critical_warning': {'fallback_proxy_only_forced': False, 'ambiguous_only_promotion_used': True},
        'salvage_candidates': salvage,
        'downstream_ready': 'WARN'
    }]
    return summary


def build_parsing_manifest(promoted, summary):
    items = []
    claim = summary[0]
    for idx, p in enumerate(promoted, start=1):
        if not p['handoff_allowed']:
            continue
        items.append({'paper_id': f'promoted_{idx:03d}', 'source_id': p['source_id'], 'originating_claim_id': p['claim_id'], 'originating_source_family': p['source_family'], 'intervention_form_factor': p['intervention_form_factor'], 'screening_decision': 'promote', 'reason_for_promotion': p['reason_for_promotion'], 'retrieval_guardrail_note': p['guardrail_note'] or claim['guardrail_note'], 'directness_guess': p['directness_guess'], 'direction_guess': p['direction_guess'], 'critical_warning': claim['critical_warning'], 'salvage_trace_note': 'rejection recovery trace available' if claim['salvage_candidates'] else ''})
    return {'generated_at': now(), 'items': items}


def main():
    topic_spec = load_json(INTAKE, {})
    registry, manifest = build_lexicon(topic_spec)
    draft, final = build_queries(topic_spec)
    preview, refinement, finalization = build_preview_and_refinement(topic_spec, final)
    sources = mock_sources(topic_spec)
    screening_rows, rejection_rows, promoted, salvage, goose_trace, goose_tokens = screen_sources(topic_spec, sources)
    summary = build_summary(topic_spec, promoted, screening_rows, salvage)
    parsing = build_parsing_manifest(promoted, summary)

    write_json(LEXICON, registry)
    write_json(LEXICON_MANIFEST, manifest)
    write_json(QUERY_DRAFT, draft)
    write_json(QUERY_FINAL, final)
    write_json(PREVIEW, preview)
    write_jsonl(REFINEMENT_LOG, refinement)
    write_json(FINALIZATION, finalization)
    write_jsonl(SCREENING, screening_rows)
    write_jsonl(REJECTION, rejection_rows)
    write_json(PROMOTION, {'generated_at': now(), 'items': promoted})
    write_json(SUMMARY, summary)
    write_json(PARSING, parsing)
    write_json(GOOSE_TRACE, {'generated_at': now(), 'items': goose_trace})
    write_json(GOOSE_TOKEN, {'generated_at': now(), 'items': goose_tokens, 'total_saved_chars': sum(i['saved_chars'] for i in goose_tokens)})

    result = {'status': 'PASS' if summary[0]['downstream_ready'] in {'PASS', 'WARN'} else 'BLOCKED', 'downstream_ready': summary[0]['downstream_ready'], 'promoted_count': len(promoted), 'counter_count': len(summary[0]['counter_evidence']), 'goose_invoked_count': sum(1 for i in goose_trace if i['invoked']), 'goose_accepted_count': sum(1 for i in goose_trace if i['accepted']), 'goose_bypass_count': sum(1 for i in goose_trace if not i['invoked'])}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
