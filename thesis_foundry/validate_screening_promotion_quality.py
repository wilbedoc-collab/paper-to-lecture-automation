#!/usr/bin/env python3
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCREENING = ROOT / '03_retrieval' / 'title_abstract_screening.jsonl'
REJECTION = ROOT / '03_retrieval' / 'rejection_log.jsonl'
PROMOTION = ROOT / '03_retrieval' / 'fulltext_promotion_manifest.json'
SUMMARY = ROOT / '03_retrieval' / 'claim_retrieval_summary.json'
TOPIC_SPEC = ROOT / '01_intake' / 'topic_spec.yaml'
REPORT = ROOT / '03_retrieval' / 'screening_promotion_quality_report.json'
LOG = ROOT / '03_retrieval' / 'screening_promotion_quality_log.jsonl'
REPAIR = ROOT / '03_retrieval' / 'screening_promotion_repair_suggestions.json'

REJECTION_ENUM = {
    'topic_mismatch', 'wrong_tissue', 'wrong_intervention', 'no_claim_attach_point', 'abstract_too_weak',
    'proxy_only_low_value', 'duplicate_or_redundant', 'too_generic', 'wrong_source_family', 'unsupported_therapeutic_leap', 'counter_candidate_saved'
}


def load_json(path, default=None):
    if not Path(path).exists():
        return default
    return json.loads(Path(path).read_text(encoding='utf-8'))


def load_jsonl(path):
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding='utf-8').splitlines() if line.strip()]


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


def parse_topic_yaml(text):
    data = {}
    for line in text.splitlines():
        if ':' not in line or line.strip().startswith('-'):
            continue
        k, v = line.split(':', 1)
        data[k.strip()] = v.strip().strip('"')
    return data


def issue(issues, logs, severity, code, block_type, claim_id, source_id, message, stage, hint):
    issues.append({'severity': severity, 'code': code, 'block_type': block_type, 'claim_id': claim_id, 'source_id': source_id, 'message': message})
    logs.append({'timestamp': now(), 'claim_id': claim_id, 'source_id': source_id, 'stage': stage, 'status': severity, 'issue_code': code, 'block_type': block_type, 'short_message': message, 'repair_hint': hint})


def main():
    screening = load_jsonl(SCREENING)
    rejection = load_jsonl(REJECTION)
    promotion = load_json(PROMOTION, {'items': []})
    summary = load_json(SUMMARY, [])
    topic_spec = parse_topic_yaml(Path(TOPIC_SPEC).read_text(encoding='utf-8')) if Path(TOPIC_SPEC).exists() else {}

    issues = []
    logs = []
    repair = {'retryable_blocks': [], 'fatal_blocks': []}
    topic_status = 'PASS'
    topic_id = topic_spec.get('topic_id', 'unknown_topic')

    screening_by_id = {r['source_id']: r for r in screening}
    rejection_by_id = {r['source_id']: r for r in rejection}
    promotion_ids = {i['source_id'] for i in promotion.get('items', [])}
    summary_claims = {c['claim_id']: c for c in summary}

    claim_quality = []
    total_screened = len(screening)
    total_rejected = len(rejection)
    total_promoted = len(promotion_ids)
    salvage_candidate_count = sum(1 for r in rejection if r.get('observed_salvage_candidate_tag'))
    duplicate_promotion_count = len(promotion_ids) != len(promotion.get('items', []))
    weak_abstract_promotions = 0
    hidden_exception_promotions = 0
    mechanistic_only_therapeutic = 0
    proxy_only_claim_blocks = 0
    biomaterial_overclaim_count = 0

    for claim in summary:
        cid = claim['claim_id']
        promoted_ids = set(claim.get('promoted_fulltext_sources', []))
        manifest_ids = {i['source_id'] for i in promotion.get('items', []) if i['claim_id'] == cid and i.get('handoff_allowed')}
        if promoted_ids != manifest_ids:
            issue(issues, logs, 'BLOCKED', 'SUMMARY_OVERSTATES_EVIDENCE', 'fatal', cid, None, 'summary promoted source ids mismatch manifest', 'summary_alignment_review', 'rebuild summary from promotion manifest')
            topic_status = 'BLOCKED'

        directness_values = []
        for sid in promoted_ids:
            row = screening_by_id.get(sid)
            if not row:
                continue
            directness_values.append(row.get('directness_guess', 'unknown'))
            if row.get('abstract_strength') == 'weak':
                weak_abstract_promotions += 1
                if row.get('direction_guess') == 'ambiguous_requires_fulltext' and row.get('directness_guess') == 'translational':
                    if 'Abstract too weak but promoted for hidden evidence check' not in row.get('observed_guardrail_note', '') and 'Abstract too weak but promoted due to high directness guess (potential hidden evidence)' not in row.get('observed_guardrail_note', ''):
                        issue(issues, logs, 'BLOCKED', 'MISSING_HIDDEN_EVIDENCE_GUARDRAIL', 'fatal', cid, sid, 'hidden evidence promotion missing required guardrail', 'promotion_review', 'add required hidden evidence guardrail')
                        topic_status = 'BLOCKED'
                    else:
                        hidden_exception_promotions += 1
                else:
                    issue(issues, logs, 'BLOCKED', 'WEAK_ABSTRACT_PROMOTED', 'fatal', cid, sid, 'weak abstract promoted without valid exception', 'promotion_review', 'demote or add valid exception trace')
                    topic_status = 'BLOCKED'
            if row.get('source_family') == 'biomaterial' and row.get('directness_guess') == 'direct_human':
                biomaterial_overclaim_count += 1
                issue(issues, logs, 'BLOCKED', 'BIOMATERIAL_OVERCLAIM_RISK', 'fatal', cid, sid, 'biomaterial evidence overclaimed as direct proof', 'promotion_review', 'downgrade directness or remove promotion')
                topic_status = 'BLOCKED'
            if row.get('attachability_score', 0) < 0.5:
                issue(issues, logs, 'BLOCKED', 'NO_CLAIM_ATTACH_POINT_PROMOTED', 'fatal', cid, sid, 'promoted source not claim-attachable enough', 'screening_review', 'reject source or fix attachability logic')
                topic_status = 'BLOCKED'

        if not any(v in {'translational', 'direct_human'} for v in directness_values):
            mechanistic_only_therapeutic += 1
            issue(issues, logs, 'BLOCKED', 'BLOCKED_UNSUPPORTED_CLAIM', 'fatal', cid, None, 'therapeutic claim lacks translational/direct support', 'promotion_review', 'exclude claim from downstream and parser handoff')
            proxy_only_claim_blocks += 1
            topic_status = 'BLOCKED'

        if not claim.get('counter_evidence'):
            issue(issues, logs, 'WARN', 'COUNTER_BALANCE_MISSING', 'retryable', cid, None, 'counter balance missing', 'promotion_review', 'try to retain at least one counter or limitation source')
            if topic_status == 'PASS':
                topic_status = 'WARN'

        if 'direct human evidence missing' in claim.get('retrieval_gaps', []):
            pass
        else:
            issue(issues, logs, 'WARN', 'GAP_ANNOTATION_MISMATCH', 'retryable', cid, None, 'no_direct_human_evidence annotation missing', 'summary_alignment_review', 'inject gap annotation into summary')
            if topic_status == 'PASS':
                topic_status = 'WARN'
            repair['retryable_blocks'].append({'claim_id': cid, 'code': 'GAP_ANNOTATION_MISMATCH'})

        claim_quality.append({
            'claim_id': cid,
            'claim_type': claim.get('claim_role'),
            'screened_count': len(screening),
            'promoted_count': len(promoted_ids),
            'active_attachable_count': len(claim.get('active_evidence', [])),
            'counter_or_limitation_present': bool(claim.get('counter_evidence')),
            'therapeutic_overreach_risk': not any(v in {'translational', 'direct_human'} for v in directness_values),
            'within_cap': len(promoted_ids) <= 5,
            'highest_directness_promoted': 'translational' if 'translational' in directness_values else (directness_values[0] if directness_values else 'unknown'),
            'downstream_ready': claim.get('downstream_ready'),
            'claim_status': 'BLOCKED_UNSUPPORTED_CLAIM' if not any(v in {'translational', 'direct_human'} for v in directness_values) else topic_status
        })

    promoted_with_missing_rejection = [sid for sid, row in screening_by_id.items() if row['observed_decision'] == 'reject' and sid not in rejection_by_id]
    for sid in promoted_with_missing_rejection:
        issue(issues, logs, 'BLOCKED', 'MISSING_REJECTION_REASON', 'retryable', None, sid, 'rejected source missing rejection log entry', 'rejection_review', 're-run rejection logging')
        repair['retryable_blocks'].append({'source_id': sid, 'code': 'MISSING_REJECTION_REASON'})
        topic_status = 'BLOCKED'

    if salvage_candidate_count > 1:
        issue(issues, logs, 'BLOCKED', 'SALVAGE_OVERUSE', 'fatal', None, None, 'salvage candidate overuse detected', 'promotion_review', 'reduce salvage to max 1 per claim')
        topic_status = 'BLOCKED'

    active_ids = {e['source_id'] for claim in summary for e in claim.get('active_evidence', [])}
    promoted_match_rate = 1.0 if promotion_ids == {sid for claim in summary for sid in claim.get('promoted_fulltext_sources', [])} else 0.0
    active_match_rate = round(len(active_ids & promotion_ids) / max(len(active_ids | promotion_ids), 1), 3)

    report = {
        'status': topic_status,
        'topic_id': topic_id,
        'validated_at': now(),
        'total_screened_sources': total_screened,
        'total_rejected_sources': total_rejected,
        'total_promoted_sources': total_promoted,
        'claim_quality': claim_quality,
        'rejection_quality': {
            'rejection_log_complete': len(promoted_with_missing_rejection) == 0,
            'unlogged_drop_count': len(promoted_with_missing_rejection),
            'salvage_candidate_count': salvage_candidate_count
        },
        'promotion_quality': {
            'duplicate_promotion_count': int(bool(duplicate_promotion_count)),
            'mechanistic_only_promotions_for_therapeutic': mechanistic_only_therapeutic,
            'proxy_only_claim_blocks': proxy_only_claim_blocks,
            'biomaterial_overclaim_count': biomaterial_overclaim_count,
            'weak_abstract_promotions': weak_abstract_promotions,
            'hidden_evidence_exception_promotions': hidden_exception_promotions
        },
        'source_family_quality': {
            'biomedical_count': sum(1 for r in screening if r.get('source_family') == 'biomedical'),
            'biomaterial_count': sum(1 for r in screening if r.get('source_family') == 'biomaterial'),
            'expected_dual_axis': True,
            'axis_gap_detected': False
        },
        'summary_alignment_quality': {
            'active_evidence_match_rate': active_match_rate,
            'promoted_source_match_rate': promoted_match_rate,
            'exact_id_match_pass_rate': promoted_match_rate,
            'gap_annotation_match_rate': 1.0 if all('direct human evidence missing' in c.get('retrieval_gaps', []) for c in summary) else 0.0,
            'guardrail_note_presence_rate': round(sum(1 for c in summary if c.get('guardrail_note')) / max(len(summary), 1), 3)
        },
        'salvage_usage': {
            'count': salvage_candidate_count,
            'allowed': salvage_candidate_count <= 1
        },
        'issues': issues,
        'downstream_ready': topic_status in {'PASS', 'WARN'}
    }

    write_json(REPORT, report)
    write_jsonl(LOG, logs)
    write_json(REPAIR, repair)
    print(json.dumps({'status': topic_status, 'downstream_ready': report['downstream_ready'], 'issue_count': len(issues)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
