#!/usr/bin/env python3
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SUPPORT = ROOT / '04_screening' / 'screened_support.csv'
THREAT = ROOT / '05_threat' / 'threat_matrix.csv'
OUT_DIR = ROOT / '06_evidence_weighting'
TABLE = OUT_DIR / 'thesis_weighted_evidence_table.csv'
REPORT = OUT_DIR / 'evidence_balance_report.md'


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    support_rows = list(csv.DictReader(SUPPORT.open('r', encoding='utf-8')))
    threat_rows = list(csv.DictReader(THREAT.open('r', encoding='utf-8')))

    weighted = []
    core_direct = bridge = proxy = 0
    for r in support_rows:
        role = r.get('evidence_role', '')
        if role == 'direct_comparison_support':
            core_direct += 1
        elif role == 'bridge_support':
            bridge += 1
        elif role == 'proxy_support':
            proxy += 1
        weighted.append({
            'PMID': r['PMID'],
            'Title': r['Title'],
            'evidence_side': 'support',
            'weight_note': 'supports_thesis_direction',
            'polarity': r['polarity'],
            'evidence_role': role
        })
    counter_direct = counter_structural = counter_contextual = 0
    for r in threat_rows:
        ctype = r.get('challenge_type', '')
        if ctype in ('direct_contradiction', 'head_to_head_absence'):
            counter_direct += 1
        elif ctype == 'context_dependence_risk':
            counter_contextual += 1
        else:
            counter_structural += 1
        weighted.append({
            'PMID': r['PMID'],
            'Title': r['Title'],
            'evidence_side': 'threat',
            'weight_note': r['threat_level'],
            'polarity': r['polarity'],
            'evidence_role': r.get('evidence_role', '')
        })

    with TABLE.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['PMID', 'Title', 'evidence_side', 'weight_note', 'polarity', 'evidence_role'])
        w.writeheader()
        w.writerows(weighted)

    support_n = len(support_rows)
    threat_n = len(threat_rows)
    serious = sum(1 for r in threat_rows if r['threat_level'] == 'serious_challenge')
    meaningful = sum(1 for r in threat_rows if r['threat_level'] == 'meaningful_caution')
    head_to_head_presence_score = core_direct
    comparison_axis_coverage_score = core_direct + bridge
    anti_aging_extension_penalty = 1
    report = f"""# Evidence Balance Report

- support_rows: {support_n}
- threat_rows: {threat_n}
- serious_challenge: {serious}
- meaningful_caution: {meaningful}
- core_comparison_support_count: {core_direct}
- bridge_support_count: {bridge}
- proxy_support_count: {proxy}
- score_counter_direct: {counter_direct}
- score_counter_structural: {counter_structural}
- score_counter_contextual: {counter_contextual}
- comparison_axis_coverage_score: {comparison_axis_coverage_score}
- head_to_head_presence_score: {head_to_head_presence_score}
- anti_aging_extension_penalty: {anti_aging_extension_penalty}

## Provisional evidence-weighted read
Direct comparison support and proxy support were separated rather than pooled.
Layer A comparison conclusions should depend on core comparison support plus bridge support, not on proxy biology alone.
If head-to-head support is absent or sparse, comparison language should be automatically downgraded.
This remains a builder-stage synthesis, not final human-reviewed judgment.
"""
    REPORT.write_text(report, encoding='utf-8')
    print({'support_rows': support_n, 'threat_rows': threat_n, 'serious_challenge': serious, 'meaningful_caution': meaningful})


if __name__ == '__main__':
    main()
