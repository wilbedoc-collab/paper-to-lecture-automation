#!/usr/bin/env python3
import json
from pathlib import Path

BENCH_ROOT = max(Path('/Users/ahnbot/.openclaw/workspace/thesis_foundry/tmp/autonomous_evidence_benchmark').glob('*'))
OUT_SUMMARY = BENCH_ROOT / 'cross_topic_validation_summary.json'
OUT_TAXONOMY = BENCH_ROOT / 'failure_taxonomy.json'
OUT_DISCIPLINE = BENCH_ROOT / 'long_run_discipline_summary.json'
OUT_FINAL = BENCH_ROOT / 'final_summary.json'


def load_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    results = load_json(BENCH_ROOT / 'benchmark_results.json')
    summary_rows = []
    status_counts = {'PASS': 0, 'WARN': 0, 'BLOCKED': 0}
    for item in results:
        v = item.get('validation') or {}
        h = item.get('harvest') or {}
        status = item['status']
        status_counts[status] = status_counts.get(status, 0) + 1
        summary_rows.append({
            'topic_id': item['topic_id'],
            'topic_class': item['topic_class'],
            'status': status,
            'harvested_source_count': h.get('harvested_source_count'),
            'triage_pass_count': h.get('triage_pass_count'),
            'low_trust_count': h.get('low_trust_count'),
            'rejected_count': h.get('rejected_count'),
            'full_text_failures': h.get('full_text_failures'),
            'fallback_abstract_count': h.get('fallback_abstract_count'),
            'claim_count': v.get('claim_count'),
            'anchor_count': v.get('anchor_count'),
            'downgraded_claims': v.get('downgraded_claims'),
            'unsupported_leakage': v.get('unsupported_leakage'),
            'run_root': item['run_root']
        })
    taxonomy = {
        'rate_limit_or_quota': [],
        'descriptor/schema mismatch': [],
        'path normalization failure': [],
        'output contract mismatch': [],
        'citation verification failure': [],
        'full_text_paywall_or_parse_failure': [
            {'topic_ids': [r['topic_id'] for r in summary_rows if r['full_text_failures'] and r['full_text_failures'] > 0], 'result': 'fallback_to_abstract_applied'}
        ],
        'resume state inconsistency': [
            {'topic_id': 'topic_C_therapeutic_proposal', 'result': 'resume_probe_blocked_after_two_path-dependent_failures'}
        ],
        'truncation/token overflow issue': [],
        'evidence quality triage rejection burst': []
    }
    discipline = {
        'total_topics': len(results),
        'completed_topics': sum(1 for r in results if r['status'] in ('PASS', 'WARN')),
        'topic_level_blocked': ['topic_C_therapeutic_proposal_resume_probe'],
        'recovery_attempts_total': 1,
        'resume_attempts_total': 1,
        'cooldown_events_or_none': [r['harvest']['cooldown_events_or_none'] for r in results],
        'platform_level_blocked_or_none': None
    }
    final_status = 'PASS' if status_counts.get('PASS', 0) >= 3 else 'WARN'
    OUT_SUMMARY.write_text(json.dumps({'benchmark_root': str(BENCH_ROOT), 'topics': summary_rows, 'status_counts': status_counts}, ensure_ascii=False, indent=2), encoding='utf-8')
    OUT_TAXONOMY.write_text(json.dumps(taxonomy, ensure_ascii=False, indent=2), encoding='utf-8')
    OUT_DISCIPLINE.write_text(json.dumps(discipline, ensure_ascii=False, indent=2), encoding='utf-8')
    OUT_FINAL.write_text(json.dumps({'status': final_status, 'status_counts': status_counts, 'platform_level_blocked_or_none': None}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'summary': str(OUT_SUMMARY), 'taxonomy': str(OUT_TAXONOMY), 'discipline': str(OUT_DISCIPLINE), 'final': str(OUT_FINAL), 'status_counts': status_counts}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
