#!/usr/bin/env python3
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCREEN = ROOT / '04_screening' / 'screened_counter.csv'
OUT_DIR = ROOT / '05_threat'
OUT_CSV = OUT_DIR / 'threat_matrix.csv'
OUT_REPORT = OUT_DIR / 'threat_assessment_report.md'


def threat_meta(row):
    c = int(row.get('counter_score') or 0)
    s = int(row.get('support_score') or 0)
    title = (row.get('Title') or '').lower()
    directness = row.get('directness_to_core_claim', '')
    if c >= 3 and s == 0:
        level = 'meaningful_caution'
    elif c >= 2 and 'fibrosis' in title:
        level = 'meaningful_caution'
    elif c >= 2:
        level = 'manageable_limitation'
    else:
        level = 'negligible_threat'
    challenge_type = 'context_dependence_risk'
    if directness == 'direct':
        challenge_type = 'direct_contradiction'
    elif directness == 'proxy':
        challenge_type = 'overextension_risk'
    if 'scar' in title and c >= 3:
        level = 'serious_challenge'
        challenge_type = 'adverse_response_risk'
    return level, challenge_type


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    with SCREEN.open('r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            level, challenge_type = threat_meta(row)
            row['threat_level'] = level
            row['challenge_type'] = challenge_type
            row['challenge_severity'] = 'high' if level in ('serious_challenge', 'meaningful_caution') else 'medium' if level == 'manageable_limitation' else 'low'
            row['claim_layer_target'] = 'Layer A' if row.get('directness_to_core_claim') == 'direct' else 'Layer B' if row.get('directness_to_core_claim') == 'semi-direct' else 'Layer C'
            rows.append(row)
    direct_support_count = 0
    support_file = ROOT / '04_screening' / 'screened_support.csv'
    if support_file.exists():
        with support_file.open('r', encoding='utf-8') as sf:
            direct_support_count = sum(1 for r in csv.DictReader(sf) if r.get('evidence_role') == 'direct_comparison_support')
    if direct_support_count == 0:
        rows.append({
            'PMID': '',
            'Title': 'STRUCTURAL GAP: no direct head-to-head comparison support detected',
            'threat_level': 'serious_challenge',
            'challenge_type': 'head_to_head_absence',
            'challenge_severity': 'high',
            'claim_layer_target': 'Layer A',
            'support_score': '',
            'counter_score': '',
            'provenance': 'system',
            'polarity': 'Counter',
            'secondary_tags': '',
            'evidence_role': 'direct_comparison_limit',
            'comparison_relevance': 'high',
            'directness_to_core_claim': 'direct',
            'bridge_support_type': 'format-dependent comparison',
            'proxy_only_flag': 'false'
        })
    with OUT_CSV.open('w', encoding='utf-8', newline='') as f:
        fieldnames = list(rows[0].keys()) if rows else ['PMID', 'Title', 'threat_level']
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    counts = {}
    for r in rows:
        counts[r['threat_level']] = counts.get(r['threat_level'], 0) + 1
    OUT_REPORT.write_text(
        '# Threat Assessment Report\n\n' + '\n'.join(f'- {k}: {v}' for k, v in sorted(counts.items())) + f'\n\n- direct_comparison_support_count: {direct_support_count}\n',
        encoding='utf-8'
    )
    print(counts)


if __name__ == '__main__':
    main()
