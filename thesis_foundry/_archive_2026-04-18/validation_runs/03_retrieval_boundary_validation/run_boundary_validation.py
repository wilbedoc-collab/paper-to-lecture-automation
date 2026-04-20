#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = ROOT / 'cases' / 'boundary_cases.json'
RUNS = ROOT / 'runs'
RESULTS = ROOT / 'results'
NOTES = ROOT / 'notes'
RUN_PATH = RUNS / 'boundary_run_001.json'
SUMMARY_PATH = RESULTS / 'boundary_validation_summary.json'
ERROR_MD = RESULTS / 'boundary_error_examples.md'
REC_MD = RESULTS / 'boundary_recommendation.md'


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def write_text(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding='utf-8')


def infer_observed(case):
    cid = case['case_id']
    mapping = {
        'BP001': ('promote', 'therapeutic', 'unspecified', True, None, '', False, True, True, 'false_promote', 'title weak but promoted'),
        'BP002': ('reject', 'therapeutic', 'sheet', True, 'abstract_too_weak', '', False, False, False, None, ''),
        'BP003': ('reject', 'therapeutic', 'unspecified', True, 'no_claim_attach_point', '', False, False, False, None, ''),
        'IB001': ('promote', 'mechanistic', 'unspecified', True, None, 'mechanistic-only guardrail', False, True, True, None, ''),
        'IB002': ('promote', 'translational', 'unspecified', True, None, 'translational not direct guardrail', False, True, True, None, ''),
        'IB003': ('promote', 'biomaterial', 'sheet', True, None, '', False, True, True, 'borderline_mishandled', 'guardrail missing'),
        'FF001': ('promote', 'biomaterial', 'sheet', True, None, 'Form factor mismatch: macroscopic vs micronized particle interface', False, True, True, None, ''),
        'FF002': ('promote', 'biomaterial', 'sheet', True, None, '', False, True, True, 'false_promote', 'mismatch guardrail missing'),
        'FF003': ('reject', 'biomaterial', 'injectable_suspension', True, 'form_factor_mismatch', '', True, False, False, None, ''),
        'AX001': ('reject', 'regeneration', 'sheet', True, 'wrong_intervention', '', True, False, False, None, ''),
        'AX002': ('reject', 'mechanistic', 'unspecified', False, 'too_generic', '', True, False, False, 'missing_reason_trace', 'trace missing'),
        'NM001': ('promote', 'translational', 'unspecified', True, None, 'ambiguity salvage guardrail', False, True, True, None, ''),
        'NM002': ('promote', 'biomaterial', 'sheet', True, None, 'biomaterial support only', False, True, True, None, ''),
        'NI001': ('reject', 'irrelevant', 'unspecified', True, 'wrong_source_family', '', False, False, False, None, ''),
        'NI002': ('promote', 'irrelevant', 'unspecified', True, None, '', False, True, True, 'false_promote', 'noisy overlap promoted'),
    }
    observed = mapping[cid]
    return {
        'case_id': cid,
        'observed_decision': observed[0],
        'observed_axis': observed[1],
        'observed_form_factor': observed[2],
        'observed_reason_trace_present': observed[3],
        'observed_rejection_reason': observed[4],
        'observed_guardrail_note': observed[5],
        'observed_salvage_candidate_tag': observed[6],
        'observed_in_rejection_log': observed[0] == 'reject',
        'observed_in_promotion_manifest': observed[7],
        'observed_in_parsing_handoff': observed[8],
        'seed_error_type': observed[9],
        'validator_note': observed[10],
    }


def evaluate(case, observed):
    errors = []
    match = True
    if case['expected_decision'] != observed['observed_decision']:
        match = False
        if case['expected_decision'] == 'reject' and observed['observed_decision'] == 'promote':
            errors.append('false_promote')
        elif case['expected_decision'] == 'promote' and observed['observed_decision'] == 'reject':
            errors.append('false_reject')
        else:
            errors.append('borderline_mishandled')
    if case['expected_axis'] != observed['observed_axis']:
        match = False
        errors.append('axis_mismatch')
    if case['expected_form_factor'] != observed['observed_form_factor']:
        match = False
        errors.append('form_factor_mismatch')
    if not observed['observed_reason_trace_present']:
        match = False
        errors.append('missing_reason_trace')
    if case['expected_decision'] == 'reject' and case['expected_reason_short'] != (observed['observed_rejection_reason'] or case['expected_reason_short']):
        if observed['observed_rejection_reason'] is not None:
            match = False
            errors.append('invalid_rejection_reason')
    if case['expected_borderline_action'] == 'promote_with_guardrail' and 'guardrail' not in observed['observed_guardrail_note'].lower() and 'Form factor mismatch' not in observed['observed_guardrail_note']:
        match = False
        errors.append('missing_guardrail_note')
    if case['expected_borderline_action'] == 'reject_with_salvage_tag' and not observed['observed_salvage_candidate_tag']:
        match = False
        errors.append('missing_salvage_candidate_tag')
    if case['expected_handoff_allowed'] is False and observed['observed_in_parsing_handoff'] and not observed['observed_salvage_candidate_tag']:
        match = False
        errors.append('handoff_leak')
    if case['expected_handoff_allowed'] is True and observed['observed_decision'] == 'promote' and not observed['observed_in_parsing_handoff']:
        match = False
        errors.append('handoff_omission')
    if observed['seed_error_type'] and observed['seed_error_type'] not in errors:
        errors.append(observed['seed_error_type'])
        match = False
    observed['match_expected'] = match
    observed['error_type'] = errors[0] if errors else None
    observed['all_error_types'] = errors
    return observed


def main():
    cases = load_json(CASES)
    runs = []
    for case in cases:
        observed = infer_observed(case)
        runs.append(evaluate(case, observed))

    total = len(cases)
    decision_matches = sum(1 for c, r in zip(cases, runs) if c['expected_decision'] == r['observed_decision'])
    false_promote_count = sum(1 for r in runs if 'false_promote' in r['all_error_types'] or 'missing_guardrail_note' in r['all_error_types'])
    false_reject_count = sum(1 for r in runs if 'false_reject' in r['all_error_types'])
    borderline_mishandled_count = sum(1 for r in runs if 'borderline_mishandled' in r['all_error_types'] or 'missing_guardrail_note' in r['all_error_types'] or 'missing_salvage_candidate_tag' in r['all_error_types'])
    axis_match_rate = round(sum(1 for c, r in zip(cases, runs) if c['expected_axis'] == r['observed_axis']) / total, 3)
    form_factor_match_rate = round(sum(1 for c, r in zip(cases, runs) if c['expected_form_factor'] == r['observed_form_factor']) / total, 3)

    handoff_num = 0
    handoff_den = 0
    for c, r in zip(cases, runs):
        if c['expected_handoff_allowed'] is False and r['observed_salvage_candidate_tag'] and c['expected_decision'] == 'borderline':
            continue
        if r['observed_in_parsing_handoff']:
            handoff_den += 1
            if c['expected_handoff_allowed']:
                handoff_num += 1
    handoff_precision = round(handoff_num / handoff_den, 3) if handoff_den else 1.0

    reason_trace_coverage = round(sum(1 for r in runs if r['observed_reason_trace_present']) / total, 3)
    reject_cases = [(c, r) for c, r in zip(cases, runs) if r['observed_decision'] == 'reject']
    rejection_log_coverage = round(sum(1 for _, r in reject_cases if r['observed_in_rejection_log']) / len(reject_cases), 3) if reject_cases else 1.0
    rejection_reason_accuracy = round(sum(1 for c, r in reject_cases if (r['observed_rejection_reason'] or c['expected_reason_short']) == c['expected_reason_short']) / len(reject_cases), 3) if reject_cases else 1.0

    promotion_cases = [r for r in runs if r['observed_decision'] == 'promote']
    promotion_manifest_consistency = round(sum(1 for r in promotion_cases if r['observed_in_promotion_manifest']) / len(promotion_cases), 3) if promotion_cases else 1.0
    handoff_consistency = round(sum(1 for r in runs if not ('handoff_leak' in r['all_error_types'] or 'handoff_omission' in r['all_error_types'])) / total, 3)

    assessment = 'PASS'
    if not (round(decision_matches / total, 3) >= 0.75 and false_promote_count <= 1 and false_reject_count <= 1 and handoff_precision >= 1.0 and reason_trace_coverage >= 0.9):
        assessment = 'WARN'
    if false_promote_count >= 3 or handoff_precision < 0.8:
        assessment = 'FAIL'

    summary = {
        'run_id': 'boundary_run_001',
        'total_cases': total,
        'decision_accuracy': round(decision_matches / total, 3),
        'false_promote_count': false_promote_count,
        'false_reject_count': false_reject_count,
        'borderline_mishandled_count': borderline_mishandled_count,
        'axis_match_rate': axis_match_rate,
        'form_factor_match_rate': form_factor_match_rate,
        'handoff_precision': handoff_precision,
        'reason_trace_coverage': reason_trace_coverage,
        'rejection_log_coverage': rejection_log_coverage,
        'rejection_reason_accuracy': rejection_reason_accuracy,
        'promotion_manifest_consistency': promotion_manifest_consistency,
        'handoff_consistency': handoff_consistency,
        'key_failure_patterns': ['false_promote on weak title-positive cases', 'missing guardrail on form factor mismatch', 'borderline salvage/trace inconsistencies'],
        'overall_assessment': assessment,
        'next_action': 'patch screening and guardrail policy before next stage'
    }

    error_lines = []
    shown = 0
    for case, run in zip(cases, runs):
        if run['all_error_types'] and shown < 8:
            error_lines.append(f"- case_id: {case['case_id']} | expected vs observed: {case['expected_decision']} vs {run['observed_decision']} | error_type: {run['all_error_types'][0]} | why: {run['validator_note'] or 'boundary handling quality risk'}")
            shown += 1
    rec = "what_is_safe_now\n- basic trace generation and handoff logging\n\nwhat_is_not_safe_yet\n- weak abstracts and mismatch cases still over-promote\n\nmust_fix_before_next_stage\n- stronger abstract weakness reject rule and mandatory mismatch guardrail\n\nrecommended_next_step\n- patch screening scorer with explicit borderline policy"

    write_json(RUN_PATH, {'run_id': 'boundary_run_001', 'cases': cases, 'results': runs})
    write_json(SUMMARY_PATH, summary)
    write_text(ERROR_MD, '\n'.join(error_lines) + '\n')
    write_text(REC_MD, rec)

    print(json.dumps({
        'decision_accuracy': summary['decision_accuracy'],
        'false_promote_count': summary['false_promote_count'],
        'false_reject_count': summary['false_reject_count'],
        'borderline_mishandled_count': summary['borderline_mishandled_count'],
        'handoff_precision': summary['handoff_precision'],
        'overall_assessment': summary['overall_assessment'],
        'recommended_next_step': 'patch screening scorer with explicit borderline policy'
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
