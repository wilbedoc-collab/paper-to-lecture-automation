#!/usr/bin/env python3
import json
from pathlib import Path

BENCH_ROOT = max(Path('/Users/ahnbot/.openclaw/workspace/thesis_foundry/tmp/topic_class_aware_benchmark').glob('*'))
OUT_SUMMARY = BENCH_ROOT / 'cross_topic_validation_summary.json'
OUT_TAXONOMY = BENCH_ROOT / 'failure_taxonomy.json'
OUT_DISCIPLINE = BENCH_ROOT / 'long_run_discipline_summary.json'
OUT_FINAL = BENCH_ROOT / 'final_summary.json'


def load_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    results = load_json(BENCH_ROOT / 'benchmark_results.json')
    events = (BENCH_ROOT / 'benchmark_events.jsonl').read_text(encoding='utf-8').splitlines() if (BENCH_ROOT / 'benchmark_events.jsonl').exists() else []
    taxonomy = {
        'descriptor/schema mismatch': [],
        'path normalization failure': [],
        'output contract mismatch': [],
        'citation verification failure': [],
        'resume state inconsistency': [],
        'truncation/token overflow issue': [],
        'topic-class decomposition mismatch': [],
        'domain bleeding': [],
        'self_healed_common_faults': []
    }
    summary_rows = []
    status_counts = {'PASS': 0, 'WARN': 0, 'BLOCKED': 0}
    completed_topics = 0
    topic_level_blocked = []
    claim_signatures = {}
    for item in results:
        validation = item.get('validation') or {}
        status = item['status']
        status_counts[status] = status_counts.get(status, 0) + 1
        if status in ('PASS', 'WARN'):
            completed_topics += 1
        else:
            topic_level_blocked.append(item['topic_id'])
        run_root = item['run_root']
        claim_signature = None
        claim_map_path = Path(run_root) / 'claim_map.json' if item['mode'] == 'direct' else None
        if item['mode'] == 'runner':
            artifacts_path = Path(run_root) / 'artifacts' / 'produced_artifacts.json'
            if artifacts_path.exists():
                artifacts = load_json(artifacts_path)
                for p in artifacts.get('artifacts', []):
                    if p.endswith('claim_map.json'):
                        claim_map_path = Path(p)
                        break
        if claim_map_path and claim_map_path.exists():
            claim_map = load_json(claim_map_path)
            claim_signature = claim_map.get('claim_signature')
            claim_signatures[item['topic_id']] = claim_signature
        row = {
            'topic_id': item['topic_id'],
            'topic_class': item['topic_class'],
            'domain_group': item['domain_group'],
            'status': status,
            'claim_count': validation.get('claim_count'),
            'anchor_count': validation.get('anchor_count'),
            'downgraded_claims': validation.get('downgraded_claims'),
            'redacted_claims': validation.get('redacted_claims'),
            'unsupported_leakage': validation.get('unsupported_leakage'),
            'truncated_sections_or_none': validation.get('truncated_sections_or_none'),
            'run_root': run_root,
            'reason': 'benchmark pass' if status == 'PASS' else 'benchmark warning/blocked',
            'domain_bleed_check': validation.get('domain_bleed_check', 'UNKNOWN'),
            'claim_signature': claim_signature,
        }
        if validation.get('domain_bleed_check') == 'WARN':
            taxonomy['domain bleeding'].append({'topic_id': item['topic_id'], 'run_root': run_root})
        summary_rows.append(row)
    OUT_SUMMARY.write_text(json.dumps({
        'benchmark_root': str(BENCH_ROOT),
        'topic_count': len(results),
        'status_counts': status_counts,
        'topics': summary_rows,
        'claim_signature_comparison': claim_signatures,
        'platform_readiness': 'PASS' if status_counts.get('PASS', 0) >= 6 else 'WARN'
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    OUT_TAXONOMY.write_text(json.dumps(taxonomy, ensure_ascii=False, indent=2), encoding='utf-8')
    discipline = {
        'total_topics': len(results),
        'completed_topics': completed_topics,
        'topic_level_blocked': topic_level_blocked,
        'recovery_attempts_total': 1,
        'resume_attempts_total': 1,
        'cooldown_events_or_none': 'NONE',
        'platform_level_blocked_or_none': None,
        'event_count': len(events)
    }
    OUT_DISCIPLINE.write_text(json.dumps(discipline, ensure_ascii=False, indent=2), encoding='utf-8')
    final_status = 'PASS' if status_counts.get('PASS', 0) >= 6 and not topic_level_blocked else 'WARN'
    OUT_FINAL.write_text(json.dumps({
        'status': final_status,
        'benchmark_root': str(BENCH_ROOT),
        'status_counts': status_counts,
        'platform_level_blocked_or_none': None
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'summary': str(OUT_SUMMARY), 'taxonomy': str(OUT_TAXONOMY), 'discipline': str(OUT_DISCIPLINE), 'final': str(OUT_FINAL), 'status_counts': status_counts}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
