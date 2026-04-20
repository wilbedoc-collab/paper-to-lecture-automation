#!/usr/bin/env python3
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROMOTION = ROOT / '03_retrieval' / 'fulltext_promotion_manifest.json'
SUMMARY = ROOT / '03_retrieval' / 'claim_retrieval_summary.json'
REJECTION = ROOT / '03_retrieval' / 'rejection_log.jsonl'
HANDOFF = ROOT / '03_harvest' / 'parsing_handoff_manifest.json'
REPORT = ROOT / '03_harvest' / 'parsing_handoff_validation_report.json'
LOG = ROOT / '03_harvest' / 'parsing_handoff_validation_log.jsonl'
REPAIR = ROOT / '03_harvest' / 'parsing_handoff_repair_suggestions.json'

REQUIRED_TOP = ['topic_id', 'generated_at', 'handoff_version', 'total_selected_sources', 'sources']
REQUIRED_SOURCE = ['source_id', 'paper_id', 'pmid_or_external_id', 'title', 'local_pdf_path_or_artifact_path', 'originating_claim_id', 'role_for_claim', 'originating_source_family', 'screening_decision', 'reason_for_promotion', 'retrieval_guardrail_note', 'directness_guess', 'direction_guess', 'rank_within_claim']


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


def log_issue(rows, source_id, claim_id, stage, status, code, msg, hint):
    rows.append({'timestamp': now(), 'source_id': source_id, 'claim_id': claim_id, 'stage': stage, 'status': status, 'issue_code': code, 'short_message': msg, 'repair_hint': hint})


def validate_paths(value):
    if not value or not isinstance(value, str):
        return 'BROKEN_SOURCE_PATH'
    p = Path(value)
    if p.is_dir():
        return 'BROKEN_SOURCE_PATH'
    if not p.exists():
        return 'FILE_NOT_FOUND_OR_DOWNLOAD_PENDING'
    return None


def main():
    promotion = load_json(PROMOTION, {'items': []})
    summary = load_json(SUMMARY, [])
    rejection = load_jsonl(REJECTION)
    handoff = load_json(HANDOFF, {})

    issues = []
    logs = []
    repair = {'safe_repairs': [], 'unsafe_repairs_forbidden': ['claim_id guessing', 'source_family reassignment', 'path invention', 'promotion reason hallucination']}
    status = 'PASS'
    repairable = True

    for field in REQUIRED_TOP:
        if field not in handoff:
            issues.append({'severity': 'BLOCKED', 'code': 'MISSING_REQUIRED_FIELD', 'source_id': None, 'claim_id': None, 'message': f'missing top field: {field}'})
            log_issue(logs, None, None, 'schema', 'BLOCKED', 'MISSING_REQUIRED_FIELD', f'missing top field: {field}', 'rebuild handoff manifest')
            status = 'BLOCKED'
    sources = handoff.get('sources', [])
    if not isinstance(sources, list) or not sources:
        issues.append({'severity': 'BLOCKED', 'code': 'MISSING_REQUIRED_FIELD', 'source_id': None, 'claim_id': None, 'message': 'sources array empty'})
        log_issue(logs, None, None, 'schema', 'BLOCKED', 'MISSING_REQUIRED_FIELD', 'sources array empty', 'rebuild handoff manifest with promoted sources')
        status = 'BLOCKED'

    promoted_map = {item['source_id']: item for item in promotion.get('items', [])}
    summary_claims = {item['claim_id']: item for item in summary}
    rejection_map = {item.get('source_id'): item for item in rejection}
    claim_counts = {}
    salvage_override_count = 0
    biomedical = 0
    biomaterial = 0
    passed = 0
    warned = 0
    blocked = 0
    reason_present = 0
    guardrail_present = 0
    directness_present = 0
    direction_present = 0
    family_present = 0
    strict_eq_pass = 0

    seen_pair = set()
    for src in sources:
        sid = src.get('source_id')
        cid = src.get('originating_claim_id')
        pair = (sid, cid)
        if pair in seen_pair:
            issues.append({'severity': 'WARN', 'code': 'DUPLICATE_SOURCE_ENTRY', 'source_id': sid, 'claim_id': cid, 'message': 'duplicate source/claim entry'})
            log_issue(logs, sid, cid, 'schema', 'WARN', 'DUPLICATE_SOURCE_ENTRY', 'duplicate source/claim entry', 'collapse trivial duplicate if identical')
        seen_pair.add(pair)

        for field in REQUIRED_SOURCE:
            if field not in src:
                issues.append({'severity': 'BLOCKED', 'code': 'MISSING_REQUIRED_FIELD', 'source_id': sid, 'claim_id': cid, 'message': f'missing source field: {field}'})
                log_issue(logs, sid, cid, 'schema', 'BLOCKED', 'MISSING_REQUIRED_FIELD', f'missing source field: {field}', 'rebuild from promotion manifest')
                status = 'BLOCKED'

        promoted = promoted_map.get(sid)
        salvage_allowed = False
        if not promoted:
            rejected = rejection_map.get(sid, {})
            if rejected.get('observed_salvage_candidate_tag') and src.get('manual_salvage_override') is True and cid in summary_claims:
                salvage_allowed = True
                salvage_override_count += 1
                issues.append({'severity': 'WARN', 'code': 'SALVAGE_OVERRIDE_APPLIED', 'source_id': sid, 'claim_id': cid, 'message': 'salvage override accepted'})
                log_issue(logs, sid, cid, 'salvage_override_check', 'WARN', 'SALVAGE_OVERRIDE_APPLIED', 'salvage override accepted', 'limit to max 1 per claim')
                status = 'WARN' if status == 'PASS' else status
            else:
                issues.append({'severity': 'BLOCKED', 'code': 'NON_PROMOTED_SOURCE_INCLUDED', 'source_id': sid, 'claim_id': cid, 'message': 'source not in promotion manifest'})
                log_issue(logs, sid, cid, 'promotion_membership', 'BLOCKED', 'NON_PROMOTED_SOURCE_INCLUDED', 'source not in promotion manifest', 'remove source or add valid salvage override')
                status = 'BLOCKED'

        if cid not in summary_claims:
            issues.append({'severity': 'BLOCKED', 'code': 'CLAIM_ID_NOT_FOUND', 'source_id': sid, 'claim_id': cid, 'message': 'claim id missing in retrieval summary'})
            log_issue(logs, sid, cid, 'claim_linkage', 'BLOCKED', 'CLAIM_ID_NOT_FOUND', 'claim id missing in retrieval summary', 'do not guess claim id')
            status = 'BLOCKED'

        upstream = promoted if promoted else None
        if upstream:
            for field in ['reason_for_promotion', 'directness_guess', 'direction_guess', 'originating_source_family']:
                upstream_value = upstream.get(field if field != 'originating_source_family' else 'source_family')
                if str(src.get(field, '')).strip() != str(upstream_value).strip():
                    issues.append({'severity': 'BLOCKED', 'code': 'TRACE_MUTATION_DETECTED', 'source_id': sid, 'claim_id': cid, 'message': f'trace mismatch in {field}'})
                    log_issue(logs, sid, cid, 'trace_equivalence_check', 'BLOCKED', 'TRACE_MUTATION_DETECTED', f'trace mismatch in {field}', 'rebuild from promotion manifest without mutating trace')
                    status = 'BLOCKED'
                else:
                    strict_eq_pass += 1
        if src.get('reason_for_promotion'):
            reason_present += 1
        else:
            issues.append({'severity': 'WARN', 'code': 'TRACE_INCOMPLETE', 'source_id': sid, 'claim_id': cid, 'message': 'reason_for_promotion missing'})
            status = 'WARN' if status == 'PASS' else status
        if src.get('retrieval_guardrail_note'):
            guardrail_present += 1
        if src.get('directness_guess'):
            directness_present += 1
        if src.get('direction_guess'):
            direction_present += 1
        if src.get('originating_source_family'):
            family_present += 1
        if src.get('originating_source_family') == 'biomedical':
            biomedical += 1
        elif src.get('originating_source_family') == 'biomaterial':
            biomaterial += 1

        path_issue = validate_paths(src.get('local_pdf_path_or_artifact_path'))
        if path_issue:
            sev = 'BLOCKED'
            issues.append({'severity': sev, 'code': path_issue, 'source_id': sid, 'claim_id': cid, 'message': 'source file not parser-ready'})
            log_issue(logs, sid, cid, 'path_check', 'BLOCKED', path_issue, 'source file not parser-ready', 'download/fetch file before parser run')
            status = 'BLOCKED'

        claim_counts[cid] = claim_counts.get(cid, 0) + 1
        if claim_counts[cid] > 5:
            issues.append({'severity': 'BLOCKED', 'code': 'CAP_EXCEEDED', 'source_id': sid, 'claim_id': cid, 'message': 'claim handoff cap exceeded'})
            log_issue(logs, sid, cid, 'cap_check', 'BLOCKED', 'CAP_EXCEEDED', 'claim handoff cap exceeded', 'reduce promoted sources for claim')
            status = 'BLOCKED'

        if src.get('originating_source_family') == 'biomaterial' and src.get('directness_guess') == 'direct_human':
            issues.append({'severity': 'BLOCKED', 'code': 'BIOMATERIAL_OVERCLAIM_RISK', 'source_id': sid, 'claim_id': cid, 'message': 'biomaterial misuse as direct efficacy proof'})
            log_issue(logs, sid, cid, 'cap_check', 'BLOCKED', 'BIOMATERIAL_OVERCLAIM_RISK', 'biomaterial misuse as direct efficacy proof', 'downgrade role/directness upstream')
            status = 'BLOCKED'

    for cid, count in claim_counts.items():
        if count <= 5:
            passed += 1

    if status == 'PASS':
        parser_ready = True
    elif status == 'WARN':
        parser_ready = True
    else:
        parser_ready = False

    warned = sum(1 for i in issues if i['severity'] == 'WARN')
    blocked = sum(1 for i in issues if i['severity'] == 'BLOCKED')

    report = {
        'status': status,
        'topic_id': handoff.get('topic_id'),
        'handoff_version': handoff.get('handoff_version'),
        'validated_at': now(),
        'total_sources': len(sources),
        'passed_sources': len(sources) - blocked,
        'warned_sources': warned,
        'blocked_sources': blocked,
        'salvage_override_count': salvage_override_count,
        'claim_coverage': [
            {
                'claim_id': cid,
                'handoff_source_count': count,
                'directness_mix': {},
                'direction_mix': {},
                'has_counter_or_limitation': False,
                'within_cap': count <= 5
            } for cid, count in claim_counts.items()
        ],
        'source_family_balance': {'biomedical': biomedical, 'biomaterial': biomaterial},
        'trace_completeness': {
            'reason_for_promotion_present_rate': round(reason_present / max(len(sources), 1), 3),
            'guardrail_note_present_rate': round(guardrail_present / max(len(sources), 1), 3),
            'directness_present_rate': round(directness_present / max(len(sources), 1), 3),
            'direction_present_rate': round(direction_present / max(len(sources), 1), 3),
            'source_family_present_rate': round(family_present / max(len(sources), 1), 3),
            'strict_equivalence_pass_rate': round(strict_eq_pass / max(len(sources) * 4, 1), 3)
        },
        'issues': issues,
        'repairable': repairable,
        'parser_ready': parser_ready
    }
    write_json(REPORT, report)
    write_jsonl(LOG, logs)
    write_json(REPAIR, repair)
    print(json.dumps({'status': status, 'parser_ready': parser_ready, 'blocked_sources': blocked, 'warned_sources': warned}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
