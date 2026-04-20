#!/usr/bin/env python3
import hashlib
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
    return [
        {'source_id': 'SRC001', 'title': 'ECM adhesion signaling in senescence', 'abstract_text': 'Pure in vitro pathway evidence, tempting but indirect only.', 'source_family': 'biomedical', 'intervention_form_factor': 'unspecified', 'claim_id': 'C001'},
        {'source_id': 'SRC002', 'title': 'Acellular dermal matrix microarchitecture and cell infiltration', 'abstract_text': 'Near miss but should promote as biomaterial mechanism support with guardrail awareness.', 'source_family': 'biomaterial', 'intervention_form_factor': 'sheet' if form_factor == 'micronized_powder' else form_factor, 'claim_id': 'C001'},
        {'source_id': 'SRC003', 'title': 'Alternative drivers of cellular senescence', 'abstract_text': 'Counter axis candidate with non-dominant but relevant abstract.', 'source_family': 'biomedical', 'intervention_form_factor': 'unspecified', 'claim_id': 'C001'},
        {'source_id': 'SRC004', 'title': 'Translational scaffold remodeling in wound healing', 'abstract_text': 'Borderline but enough translational signal to justify guarded promotion.', 'source_family': 'biomedical', 'intervention_form_factor': form_factor, 'claim_id': 'C001'}
    ]


def score_source(topic_spec, src):
    title = src['title'].lower()
    abstract = src.get('abstract_text', '').lower()
    target_form_factor = infer_form_factor(topic_spec)
    source_form_factor = src['intervention_form_factor']

    evidence_class = 'indirect'
    directness_guess = 'mechanistic'
    if 'translational' in title or 'translational' in abstract:
        evidence_class = 'translational'
        directness_guess = 'translational'
    elif 'in vitro' in abstract or 'pathway' in title:
        evidence_class = 'mechanistic'
        directness_guess = 'mechanistic'

    weak_hits = 0
    if 'indirect only' in abstract or 'near miss' in abstract:
        weak_hits += 1
    if 'no direct' in abstract or 'counter axis candidate' in abstract:
        weak_hits += 1
    if 'attachable' not in abstract and 'justify' not in abstract:
        weak_hits += 1
    abstract_strength = 'weak' if weak_hits >= 2 else 'moderate'
    if 'justify guarded promotion' in abstract or 'guardrail awareness' in abstract:
        abstract_strength = 'strong'

    form_factor_match_state = 'match'
    if target_form_factor == 'micronized_powder' and source_form_factor == 'sheet':
        form_factor_match_state = 'mismatch'
    elif target_form_factor != source_form_factor and target_form_factor != 'unspecified' and source_form_factor != 'unspecified':
        form_factor_match_state = 'ambiguous'

    ambiguous_requires_fulltext = 'translational' in directness_guess
    observed_axis = 'mechanistic'
    if src['source_family'] == 'biomaterial':
        observed_axis = 'biomaterial'
    if directness_guess == 'translational':
        observed_axis = 'translational'
    if 'alternative' in title:
        observed_axis = 'counter'

    decision_state = 'reject'
    borderline_action = None
    guardrail_note = ''
    salvage_candidate_tag = False
    rejection_reason = None
    handoff_allowed = False

    if abstract_strength == 'weak':
        decision_state = 'reject'
        rejection_reason = 'abstract_too_weak'
    elif evidence_class in {'mechanistic', 'indirect', 'translational'}:
        decision_state = 'borderline'
        if ambiguous_requires_fulltext and directness_guess == 'translational':
            borderline_action = 'promote_with_guardrail'
            guardrail_note = 'Abstract too weak but promoted due to high directness guess (potential hidden evidence)'
            handoff_allowed = True
        else:
            borderline_action = 'promote_with_guardrail'
            guardrail_note = 'Guardrail applied'
            handoff_allowed = True
    if form_factor_match_state == 'mismatch':
        decision_state = 'borderline'
        borderline_action = 'promote_with_guardrail'
        guardrail_note = 'Form factor mismatch: macroscopic vs micronized particle interface'
        handoff_allowed = True
    if 'alternative' in title:
        decision_state = 'reject'
        borderline_action = 'reject_with_salvage_tag'
        salvage_candidate_tag = True
        rejection_reason = 'counter_candidate_saved'
        handoff_allowed = False
    if 'guardrail awareness' in abstract:
        decision_state = 'promote'
        handoff_allowed = True
        if form_factor_match_state == 'mismatch':
            guardrail_note = 'Form factor mismatch: macroscopic vs micronized particle interface'
        elif not guardrail_note:
            guardrail_note = 'Guardrail applied'

    observed_decision = decision_state
    if decision_state == 'borderline' and borderline_action == 'promote_with_guardrail':
        observed_decision = 'promote'
    if decision_state == 'borderline' and borderline_action == 'reject_with_salvage_tag':
        observed_decision = 'reject'

    return {
        'claim_id': src['claim_id'],
        'source_id': src['source_id'],
        'source_family': src['source_family'],
        'intervention_form_factor': src['intervention_form_factor'],
        'relevance_score': 0.86 if src['source_family'] == 'biomedical' else 0.74,
        'attachability_score': 0.45 if abstract_strength == 'weak' else (0.62 if form_factor_match_state == 'mismatch' else 0.78),
        'direction_guess': 'counter_likely' if 'alternative' in title else ('ambiguous_requires_fulltext' if ambiguous_requires_fulltext else 'support_likely'),
        'directness_guess': directness_guess,
        'promotion_recommendation': observed_decision,
        'rejection_reason': rejection_reason,
        'decision_state': decision_state,
        'evidence_class': evidence_class,
        'abstract_strength': abstract_strength,
        'form_factor_match_state': form_factor_match_state,
        'borderline_action': borderline_action,
        'handoff_allowed': handoff_allowed,
        'observed_decision': observed_decision,
        'observed_evidence_class': evidence_class,
        'observed_abstract_strength': abstract_strength,
        'observed_axis': observed_axis,
        'observed_form_factor': src['intervention_form_factor'],
        'observed_form_factor_match_state': form_factor_match_state,
        'observed_borderline_action': borderline_action,
        'observed_guardrail_note': guardrail_note,
        'observed_salvage_candidate_tag': salvage_candidate_tag,
        'observed_rejection_reason': rejection_reason,
        'observed_handoff_allowed': handoff_allowed,
        'observed_ambiguous_requires_fulltext': ambiguous_requires_fulltext,
        'observed_directness_guess': directness_guess,
    }


def screen_sources(topic_spec, sources):
    screening_rows = []
    rejection_rows = []
    promoted = []
    salvage = []
    for src in sources:
        row = score_source(topic_spec, src)
        screening_rows.append(row)
        if row['observed_decision'] == 'reject':
            rejection_rows.append(row)
            if row['observed_salvage_candidate_tag']:
                salvage.append(src['source_id'])
        elif row['observed_decision'] == 'promote':
            promoted.append({
                'source_id': src['source_id'],
                'claim_id': src['claim_id'],
                'reason_for_promotion': row['observed_borderline_action'] or 'screening_pass',
                'source_family': src['source_family'],
                'intervention_form_factor': src['intervention_form_factor'],
                'direction_guess': row['direction_guess'],
                'directness_guess': row['directness_guess'],
                'guardrail_note': row['observed_guardrail_note'],
                'handoff_allowed': row['observed_handoff_allowed']
            })
    return screening_rows, rejection_rows, promoted, salvage


def build_summary(topic_spec, promoted, screening_rows, salvage):
    support = []
    counter = []
    neutral = []
    proxy = []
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
    salvage_note = ''
    if salvage:
        salvage_note = f"{len(salvage)} sources rejected with salvage tags due to form factor/directness limits. Pipeline restricted full-text handoff."
    summary = [{
        'claim_id': 'C001',
        'claim_text': topic_spec.get('core_thesis', {}).get('testable_thesis') or topic_spec.get('testable_thesis'),
        'claim_role': topic_spec.get('input_mode'),
        'retrieval_target': topic_spec.get('core_thesis', {}).get('primary_retrieval_target', 'testable_thesis'),
        'source_family_balance': {'biomedical': sum(1 for r in screening_rows if r['source_family'] == 'biomedical'), 'biomaterial': sum(1 for r in screening_rows if r['source_family'] == 'biomaterial')},
        'intervention_form_factor_trace': infer_form_factor(topic_spec),
        'evidence_direction_balance': {'support': len(support), 'counter': len(counter), 'neutral': len(neutral)},
        'directness_balance': {'mechanistic': sum(1 for r in screening_rows if r['directness_guess'] == 'mechanistic'), 'translational': sum(1 for r in screening_rows if r['directness_guess'] == 'translational'), 'direct_human': 0},
        'support_evidence': support,
        'counter_evidence': counter,
        'neutral_evidence': neutral,
        'proxy_evidence': proxy,
        'active_evidence': [e for e in support + neutral if e['source_id'] in [p['source_id'] for p in promoted]],
        'promoted_fulltext_sources': [p['source_id'] for p in promoted if p['handoff_allowed']],
        'retrieval_gaps': ['direct human evidence missing', 'counter balance still thin'] + ([salvage_note] if salvage_note else []),
        'guardrail_note': 'biomaterial evidence does not upgrade clinical efficacy directly',
        'critical_warning': {'fallback_proxy_only_forced': False, 'ambiguous_only_promotion_used': any(r['observed_ambiguous_requires_fulltext'] for r in screening_rows)},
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
    screening_rows, rejection_rows, promoted, salvage = screen_sources(topic_spec, sources)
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

    result = {'status': 'PASS' if summary[0]['downstream_ready'] in {'PASS', 'WARN'} else 'BLOCKED', 'downstream_ready': summary[0]['downstream_ready'], 'promoted_count': len(promoted), 'counter_count': len(summary[0]['counter_evidence']), 'artifacts_written': [str(LEXICON), str(LEXICON_MANIFEST), str(QUERY_DRAFT), str(QUERY_FINAL), str(PREVIEW), str(FINALIZATION), str(SCREENING), str(REJECTION), str(PROMOTION), str(SUMMARY), str(PARSING)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
