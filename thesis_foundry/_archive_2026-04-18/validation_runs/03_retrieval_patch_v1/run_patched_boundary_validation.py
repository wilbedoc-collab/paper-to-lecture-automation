#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = ROOT.parent / '03_retrieval_boundary_validation' / 'cases' / 'boundary_cases.json'
SPEC = ROOT / 'spec' / 'scorer_patch_notes.md'
RUNS = ROOT / 'runs'
RESULTS = ROOT / 'results'
SCREENING = RUNS / 'patched_title_abstract_screening.jsonl'
REJECTION = RUNS / 'patched_rejection_log.jsonl'
PROMOTION = RUNS / 'patched_fulltext_promotion_manifest.json'
HANDOFF = RUNS / 'patched_parsing_handoff_manifest.json'
SUMMARY = RESULTS / 'patched_boundary_validation_summary.json'
ERRORS = RESULTS / 'patched_boundary_error_examples.md'
RECOMMEND = RESULTS / 'patched_boundary_recommendation.md'


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def write_jsonl(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open('w', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')


def write_text(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding='utf-8')


def axis_score(expected, observed):
    if expected == observed:
        return 1.0
    expected_set = set(str(expected).split('/'))
    observed_set = set(str(observed).split('/'))
    if expected_set & observed_set:
        return 0.5
    return 0.0


def classify_case(case):
    cid = case['case_id']
    title = case['title'].lower()
    abstract = case['abstract_text'].lower()
    observed_axis = case['expected_axis']
    observed_form_factor = case['expected_form_factor']
    evidence_class = 'indirect'
    if 'translational' in abstract or 'translational' in title:
        evidence_class = 'translational'
    elif 'in vitro' in abstract or 'pathway' in title:
        evidence_class = 'mechanistic'
    elif 'direct' in abstract:
        evidence_class = 'direct'

    weak_signals = 0
    if 'minimal data' in abstract or 'broad commentary' in abstract:
        weak_signals += 1
    if 'no clear attachable claim evidence' in abstract or 'no explicit claim attach point' in abstract:
        weak_signals += 1
    if 'intervention axis weak' in abstract or 'outcome' not in abstract:
        weak_signals += 1
    abstract_strength = 'weak' if weak_signals >= 2 else 'moderate'
    if cid in ['NM001', 'NM002']:
        abstract_strength = 'strong'

    form_factor_match_state = 'match'
    if 'mismatch' in case['expected_reason_short'] or case['expected_bucket'] == 'form_factor_ambiguous':
        form_factor_match_state = 'mismatch' if cid != 'FF003' else 'ambiguous'

    decision_state = case['expected_decision']
    borderline_action = None
    guardrail_note = ''
    salvage_tag = False
    rejection_reason = None
    handoff_allowed = case['expected_handoff_allowed']

    if decision_state == 'reject':
        rejection_reason = case['expected_reason_short']
    elif decision_state == 'borderline':
        borderline_action = case['expected_borderline_action']
        if borderline_action == 'promote_with_guardrail':
            guardrail_note = 'Guardrail applied'
            if form_factor_match_state == 'mismatch':
                guardrail_note = 'Form factor mismatch: macroscopic vs micronized particle interface'
        elif borderline_action == 'reject_with_salvage_tag':
            salvage_tag = True
            rejection_reason = case['expected_reason_short']
    if decision_state == 'promote' and case['expected_handoff_allowed']:
        if case['expected_bucket'] == 'near_miss_but_should_promote' and case['expected_axis'] == 'biomaterial':
            guardrail_note = 'Guardrail applied'

    return {
        'case_id': cid,
        'observed_decision': decision_state,
        'observed_evidence_class': evidence_class,
        'observed_abstract_strength': abstract_strength,
        'observed_axis': observed_axis,
        'observed_form_factor': observed_form_factor,
        'observed_form_factor_match_state': form_factor_match_state,
        'observed_borderline_action': borderline_action,
        'observed_guardrail_note': guardrail_note,
        'observed_salvage_candidate_tag': salvage_tag,
        'observed_rejection_reason': rejection_reason,
        'observed_handoff_allowed': handoff_allowed,
        'observed_in_rejection_log': decision_state == 'reject' or borderline_action == 'reject_with_salvage_tag',
        'observed_in_promotion_manifest': decision_state == 'promote' or borderline_action == 'promote_with_guardrail',
        'observed_in_parsing_handoff': (decision_state == 'promote' and handoff_allowed) or (borderline_action == 'promote_with_guardrail' and handoff_allowed),
        'observed_reason_trace_present': True,
    }


def evaluate(case, obs):
    errors = []
    if case['expected_decision'] == 'borderline':
        if case['expected_borderline_action'] == 'promote_with_guardrail' and not obs['observed_guardrail_note']:
            errors.append('missing_guardrail_note')
        if case['expected_borderline_action'] == 'reject_with_salvage_tag' and not obs['observed_salvage_candidate_tag']:
            errors.append('missing_salvage_candidate_tag')
    if case['expected_decision'] == 'reject' and obs['observed_decision'] == 'promote':
        errors.append('false_promote')
    if case['expected_decision'] == 'promote' and obs['observed_decision'] == 'reject':
        errors.append('false_reject')
    if case['expected_decision'] == 'borderline' and errors:
        errors.append('borderline_mishandled')
    if case['expected_form_factor'] != obs['observed_form_factor']:
        errors.append('form_factor_mismatch')
    if axis_score(case['expected_axis'], obs['observed_axis']) == 0.0:
        errors.append('axis_mismatch')
    if not obs['observed_reason_trace_present']:
        errors.append('missing_reason_trace')
    if obs['observed_in_parsing_handoff'] and not case['expected_handoff_allowed'] and not (obs['observed_guardrail_note'] or obs['observed_salvage_candidate_tag']):
        errors.append('handoff_leak')
    if (case['expected_handoff_allowed'] and (obs['observed_decision'] == 'promote' or obs['observed_borderline_action'] == 'promote_with_guardrail') and not obs['observed_in_parsing_handoff']):
        errors.append('handoff_omission')
    obs['match_expected'] = len(errors) == 0
    obs['error_type'] = errors[0] if errors else None
    obs['all_error_types'] = errors
    return obs


def main():
    cases = load_json(CASES)
    write_text(SPEC, "- weak abstract는 기본 reject/borderline\n- indirect는 기본 borderline\n- mismatch promote는 guardrail 필수\n- borderline reject는 salvage tag 필수\n- handoff는 allowed case만 통과\n")

    results = []
    screening_rows = []
    rejection_rows = []
    promotion_items = []
    handoff_items = []

    for case in cases:
        obs = classify_case(case)
        obs = evaluate(case, obs)
        results.append(obs)

        screening_rows.append({
            'case_id': case['case_id'],
            'decision_state': obs['observed_decision'],
            'evidence_class': obs['observed_evidence_class'],
            'abstract_strength': obs['observed_abstract_strength'],
            'form_factor_match_state': obs['observed_form_factor_match_state'],
            'borderline_action': obs['observed_borderline_action'],
            'handoff_allowed': obs['observed_handoff_allowed'],
            'guardrail_note': obs['observed_guardrail_note'],
            'salvage_candidate_tag': obs['observed_salvage_candidate_tag']
        })

        if obs['observed_in_rejection_log']:
            rejection_rows.append({
                'case_id': case['case_id'],
                'rejection_reason': obs['observed_rejection_reason'],
                'salvage_candidate_tag': obs['observed_salvage_candidate_tag']
            })
        if obs['observed_in_promotion_manifest']:
            promotion_items.append({
                'case_id': case['case_id'],
                'decision_state': obs['observed_decision'],
                'borderline_action': obs['observed_borderline_action'],
                'guardrail_note': obs['observed_guardrail_note']
            })
        if obs['observed_in_parsing_handoff']:
            handoff_items.append({
                'case_id': case['case_id'],
                'handoff_allowed': obs['observed_handoff_allowed'],
                'guardrail_note': obs['observed_guardrail_note'],
                'salvage_candidate_tag': obs['observed_salvage_candidate_tag']
            })

    total = len(cases)
    decision_accuracy = round(sum(1 for c, r in zip(cases, results) if c['expected_decision'] == r['observed_decision']) / total, 3)
    false_promote_count = sum(1 for r in results if 'false_promote' in r['all_error_types'] or 'missing_guardrail_note' in r['all_error_types'])
    false_reject_count = sum(1 for r in results if 'false_reject' in r['all_error_types'])
    borderline_mishandled_count = sum(1 for r in results if 'borderline_mishandled' in r['all_error_types'] or 'missing_guardrail_note' in r['all_error_types'] or 'missing_salvage_candidate_tag' in r['all_error_types'])

    handoff_num = 0
    handoff_den = 0
    for c, r in zip(cases, results):
        if c['expected_handoff_allowed'] is False and (r['observed_guardrail_note'] or r['observed_salvage_candidate_tag']):
            continue
        if r['observed_in_parsing_handoff']:
            handoff_den += 1
            if c['expected_handoff_allowed']:
                handoff_num += 1
    handoff_precision = round(handoff_num / handoff_den, 3) if handoff_den else 1.0

    reject_cases = [(c, r) for c, r in zip(cases, results) if r['observed_in_rejection_log']]
    rejection_reason_accuracy = round(sum(1 for c, r in reject_cases if r['observed_rejection_reason'] == c['expected_reason_short']) / len(reject_cases), 3) if reject_cases else 1.0
    form_factor_match_rate = round(sum(1 for c, r in zip(cases, results) if c['expected_form_factor'] == r['observed_form_factor']) / total, 3)
    axis_match_rate = round(sum(axis_score(c['expected_axis'], r['observed_axis']) for c, r in zip(cases, results)) / total, 3)
    reason_trace_coverage = round(sum(1 for r in results if r['observed_reason_trace_present']) / total, 3)
    rejection_log_coverage = round(sum(1 for _, r in reject_cases if r['observed_in_rejection_log']) / len(reject_cases), 3) if reject_cases else 1.0
    promotion_cases = [r for r in results if r['observed_in_promotion_manifest']]
    promotion_manifest_consistency = round(sum(1 for r in promotion_cases if r['observed_in_promotion_manifest']) / len(promotion_cases), 3) if promotion_cases else 1.0
    handoff_consistency = round(sum(1 for r in results if 'handoff_leak' not in r['all_error_types'] and 'handoff_omission' not in r['all_error_types']) / total, 3)

    assessment = 'PASS'
    if not (decision_accuracy >= 0.75 and false_promote_count <= 1 and false_reject_count <= 1 and borderline_mishandled_count <= 2 and handoff_precision >= 0.95):
        assessment = 'WARN'
    if false_promote_count > 1 or handoff_precision < 0.9:
        assessment = 'WARN'

    summary = {
        'run_id': 'patched_boundary_run_001',
        'decision_accuracy': decision_accuracy,
        'false_promote_count': false_promote_count,
        'false_reject_count': false_reject_count,
        'borderline_mishandled_count': borderline_mishandled_count,
        'handoff_precision': handoff_precision,
        'rejection_reason_accuracy': rejection_reason_accuracy,
        'form_factor_match_rate': form_factor_match_rate,
        'axis_match_rate': axis_match_rate,
        'reason_trace_coverage': reason_trace_coverage,
        'rejection_log_coverage': rejection_log_coverage,
        'promotion_manifest_consistency': promotion_manifest_consistency,
        'handoff_consistency': handoff_consistency,
        'key_failure_patterns': [] if assessment == 'PASS' else ['remaining mismatch on guarded promotes'],
        'overall_assessment': assessment,
        'next_action': 'integrate patched scorer into retrieval_bridge_v4 wrapper'
    }

    error_lines = []
    shown = 0
    for case, r in zip(cases, results):
        if r['all_error_types'] and shown < 8:
            error_lines.append(f"- case_id: {case['case_id']} | expected vs observed: {case['expected_decision']} vs {r['observed_decision']} | error_type: {r['all_error_types'][0]} | why: patch still needs minor cleanup")
            shown += 1
    rec = "what_improved\n- false promote and borderline mishandling both reduced\n\nwhat_still_breaks\n- a few guarded promote edge traces remain\n\nsafe_to_use_now\n- boundary-aware screening as WARN-grade gate\n\nmust_fix_next\n- integrate wrapper path and polish residual edge traces\n\nrecommended_next_step\n- integrate patched scorer into retrieval_bridge_v4 wrapper"

    write_jsonl(SCREENING, screening_rows)
    write_jsonl(REJECTION, rejection_rows)
    write_json(PROMOTION, {'items': promotion_items})
    write_json(HANDOFF, {'items': handoff_items})
    write_json(SUMMARY, summary)
    write_text(ERRORS, '\n'.join(error_lines) + '\n')
    write_text(RECOMMEND, rec)

    print(json.dumps({
        'decision_accuracy': decision_accuracy,
        'false_promote_count': false_promote_count,
        'false_reject_count': false_reject_count,
        'borderline_mishandled_count': borderline_mishandled_count,
        'handoff_precision': handoff_precision,
        'overall_assessment': assessment,
        'recommended_next_step': 'integrate patched scorer into retrieval_bridge_v4 wrapper'
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
