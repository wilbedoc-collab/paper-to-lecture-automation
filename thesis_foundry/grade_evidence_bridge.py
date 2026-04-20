#!/usr/bin/env python3
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOPIC_SPEC = ROOT / '01_intake' / 'topic_spec.json'
RETRIEVAL = ROOT / '03_retrieval' / 'claim_retrieval_summary.json'
CLAIM_MAP = ROOT / '06_claim_control' / 'claim_map.json'
HANDOFF = ROOT / '06_claim_control' / 'claim_control_handoff_manifest.json'
GRADE = ROOT / '06_claim_control' / 'evidence_grading.json'
TRACE = ROOT / '06_claim_control' / 'evidence_grading_trace.json'
VALIDATION = ROOT / '06_claim_control' / 'evidence_grading_validation.json'
CONFLICT = ROOT / '06_claim_control' / 'evidence_conflict_log.jsonl'
SCHEMA = ROOT / '06_claim_control' / 'evidence_grading_schema.json'

GRADE_ORDER = ['L1','L2','L3','L4','L5']
DIRECTNESS_ORDER = {'proxy': 1, 'mechanistic': 2, 'translational': 3, 'direct_human': 4, 'unknown': 0}


def load_json(path, default=None):
    if not Path(path).exists():
        return default
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def write_jsonl(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open('w', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')


def now():
    return datetime.now(timezone.utc).isoformat()


def min_grade(a, b):
    return GRADE_ORDER[min(GRADE_ORDER.index(a), GRADE_ORDER.index(b))]


def downgrade_one(level):
    idx = GRADE_ORDER.index(level)
    return GRADE_ORDER[max(0, idx - 1)]


def highest_directness(items):
    if not items:
        return 'unknown'
    return max((i['evidence_directness'] for i in items), key=lambda x: DIRECTNESS_ORDER.get(x, 0))


def role_base_grade(role, highest_directness_value):
    if role == 'therapeutic_proposal':
        if highest_directness_value == 'direct_human':
            return 'L4'
        if highest_directness_value == 'translational':
            return 'L3'
        if highest_directness_value == 'mechanistic':
            return 'L2'
        return 'L1'
    if role == 'mechanism':
        return 'L3' if highest_directness_value in {'mechanistic', 'translational'} else 'L2'
    if role == 'pathogenesis':
        return 'L3' if highest_directness_value in {'mechanistic', 'translational'} else 'L2'
    return 'L2'


def main():
    handoff = load_json(HANDOFF, {})
    if not handoff:
        raise SystemExit('missing handoff manifest')

    claim_units = handoff.get('claim_units', [])
    grading_rows = []
    trace_rows = []
    conflict_rows = []
    blocked = []

    for claim in claim_units:
        cid = claim['claim_id']
        role = claim['claim_role']
        active = claim['active_evidence']
        supporting = claim['supporting_pool']
        excluded = claim['excluded_evidence']
        counter = claim['counter_evidence']
        limitation = claim['limitation_evidence']
        ceiling = claim['mutated_claim_strength_ceiling']

        active_count = len(active)
        support_directness = highest_directness(active)
        counter_directness = highest_directness(counter + limitation)
        base = role_base_grade(role, support_directness)
        final_grade = min_grade(base, ceiling)
        downgraded = False
        downgrade_reasons = []
        escalation_blockers = []

        if active_count == 0:
            final_grade = 'L1'
            downgrade_reasons.append('zero_active_evidence')

        if role == 'therapeutic_proposal' and support_directness not in {'direct_human', 'translational'}:
            final_grade = min_grade(final_grade, 'L3')
            downgrade_reasons.append('no_human_or_translational_support')
        if role == 'therapeutic_proposal' and support_directness in {'mechanistic', 'proxy'}:
            final_grade = min_grade(final_grade, 'L2' if support_directness == 'mechanistic' else 'L1')
            downgrade_reasons.append('mechanistic_or_proxy_only_support')
        if role == 'therapeutic_proposal' and any(e['source_family'] == 'biomaterial' for e in active) and not any(e['source_family'] == 'biomedical' for e in active):
            final_grade = 'L1'
            downgrade_reasons.append('biomaterial_only_evidence')
        if DIRECTNESS_ORDER.get(counter_directness, 0) >= DIRECTNESS_ORDER.get(support_directness, 0) and counter_directness != 'unknown':
            final_grade = downgrade_one(final_grade)
            downgraded = True
            downgrade_reasons.append('asymmetric_directness_counter_downgrade')
            conflict_rows.append({'timestamp': now(), 'claim_id': cid, 'support_highest_directness': support_directness, 'counter_highest_directness': counter_directness, 'resolution': 'forced_downgrade'})
        if (counter or limitation) and not any(e['source_id'] in [a['source_id'] for a in counter + limitation] for e in active):
            # mandatory counter anchor must exist in anchors, so include strongest counter source id
            pass
        anchor_ids = [e['source_id'] for e in active[:2]]
        if (counter or limitation):
            strongest_counter = (counter + limitation)[0]['source_id'] if (counter + limitation) else None
            if strongest_counter and strongest_counter not in anchor_ids:
                anchor_ids.append(strongest_counter)
        if downgraded and not any(src in [e['source_id'] for e in counter + limitation] for src in anchor_ids):
            blocked.append({'claim_id': cid, 'reason': 'downgraded_claim_missing_counter_anchor'})

        grade_status = 'PASS'
        if downgrade_reasons or supporting:
            grade_status = 'WARN'
        if final_grade == 'L1' and role == 'therapeutic_proposal':
            grade_status = 'WARN'

        allowed_language = []
        forbidden_language = []
        drafting_policy = 'normal_include'
        if final_grade == 'L1':
            allowed_language = ['currently unsupported', 'currently refuted by available evidence', 'no attachable active evidence remains']
            forbidden_language = ['proves', 'clinically proven', 'established benefit', 'clearly effective']
            drafting_policy = 'negative_only' if active_count > 0 else 'drop'
        elif final_grade == 'L2':
            allowed_language = ['hypothetical', 'testable hypothesis', 'requires stronger evidence']
            forbidden_language = ['proves', 'clinically proven', 'established benefit', 'clearly effective']
            drafting_policy = 'cautious_include'
        elif final_grade == 'L3':
            allowed_language = ['mechanistically plausible', 'consistent with', 'supports framing']
            forbidden_language = ['proves', 'clinically proven', 'established benefit', 'clearly effective']
            drafting_policy = 'cautious_include'
        elif final_grade == 'L4':
            allowed_language = ['suggests', 'supported by translational and mechanistic evidence']
            forbidden_language = []
            drafting_policy = 'normal_include'

        grading_guardrail_note = '; '.join(downgrade_reasons) if downgrade_reasons else ''
        trace_rows.append({'claim_id': cid, 'active_ids': [e['evidence_id'] for e in active], 'supporting_pool_ids': [e['evidence_id'] for e in supporting], 'excluded_ids': [e['evidence_id'] for e in excluded], 'base_grade': base, 'final_grade': final_grade, 'ceiling': ceiling, 'downgrade_reasons': downgrade_reasons})

        grading_rows.append({
            'claim_id': cid,
            'claim_text': claim['claim_text'],
            'claim_role': role,
            'claim_strength_ceiling': ceiling,
            'final_grade': final_grade,
            'grade_status': grade_status,
            'active_evidence_count': active_count,
            'directness_profile': {'support_highest': support_directness, 'counter_highest': counter_directness},
            'evidence_direction_profile': {'support_count': len(active), 'counter_count': len(counter), 'limitation_count': len(limitation)},
            'source_family_profile': claim['source_family_balance'],
            'supporting_source_ids': [e['source_id'] for e in active],
            'counter_source_ids': [e['source_id'] for e in counter],
            'neutral_source_ids': [],
            'anchor_source_ids': anchor_ids,
            'limitations': [e['source_id'] for e in limitation],
            'retrieval_gaps': claim['trace_summary'],
            'guardrail_note': claim['guardrail_note'],
            'downgrade_reasons': downgrade_reasons,
            'escalation_blockers': [e['reason'] for e in claim['escalation_blocked']],
            'allowed_language': allowed_language,
            'forbidden_language': forbidden_language,
            'drafting_policy': drafting_policy,
            'downstream_ready': grade_status != 'BLOCKED',
            'grade_basis_active_evidence_ids': [e['evidence_id'] for e in active],
            'grade_basis_approved_short_findings': [e['approved_short_finding'] for e in active],
            'downgraded_by_counter_or_limitation': downgraded,
            'excluded_from_grade_ids': [e['evidence_id'] for e in excluded],
            'supporting_pool_ids': [e['evidence_id'] for e in supporting],
            'escalation_blocked_ids': [e['evidence_id'] for e in claim['escalation_blocked']],
            'grading_guardrail_note': grading_guardrail_note,
            'original_claim_strength_ceiling': claim['original_claim_strength_ceiling'],
            'mutated_claim_strength_ceiling': claim['mutated_claim_strength_ceiling'],
            'ceiling_mutation_reason': claim['claim_strength_ceiling_mutation_reason']
        })

    validation_status = 'PASS'
    issues = []
    if blocked:
        validation_status = 'BLOCKED'
        for b in blocked:
            issues.append({'claim_id': b['claim_id'], 'issue': b['reason']})
    validation = {'status': validation_status, 'validated_at': now(), 'issues': issues}
    write_json(GRADE, grading_rows[0] if len(grading_rows) == 1 else {'claims': grading_rows})
    write_json(TRACE, {'generated_at': now(), 'claims': trace_rows})
    write_json(VALIDATION, validation)
    write_jsonl(CONFLICT, conflict_rows)
    write_json(SCHEMA, {'version': 'v1', 'source': 'claim_control_handoff_manifest_only'})
    print(json.dumps({'status': validation_status, 'claims': len(grading_rows), 'blocked': len(blocked)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
