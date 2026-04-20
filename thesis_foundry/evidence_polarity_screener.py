#!/usr/bin/env python3
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEDUP = ROOT / '03_harvest' / 'deduped_metadata.json'
OUT_DIR = ROOT / '04_screening'
SUPPORT_CSV = OUT_DIR / 'screened_support.csv'
COUNTER_CSV = OUT_DIR / 'screened_counter.csv'
REPORT = OUT_DIR / 'polarity_screening_report.md'

SUPPORT_TERMS = ['chemot', 'recruit', 'repair', 'regener', 'healing', 'pro-repair', 'fibroblast']
COUNTER_TERMS = ['fibrosis', 'inflamm', 'scar', 'adverse', 'harm', 'deleterious', 'chronic']


def classify(rec):
    text = ' '.join([
        rec.get('Title', ''),
        rec.get('Abstract', ''),
        rec.get('source_query', '')
    ]).lower()
    s = sum(1 for t in SUPPORT_TERMS if t in text)
    c = sum(1 for t in COUNTER_TERMS if t in text)
    provenance = rec.get('provenance', '')
    source_query = rec.get('source_query', '').lower()
    if provenance == 'support' and s >= c:
        polarity = 'Support'
    elif provenance == 'counter' and c > s:
        polarity = 'Counter'
    elif provenance == 'counter' and c == s and c > 0:
        polarity = 'Limiting'
    elif provenance == 'support' and c > s:
        polarity = 'Limiting'
    else:
        polarity = 'Irrelevant'
    tags = []
    if 'mechanis' in text or 'signal' in text:
        tags.append('mechanistic_support')
    if 'wound' in text or 'repair' in text:
        tags.append('translational_support')
    if 'review' in text:
        tags.append('review_only')
    if any(t in text for t in COUNTER_TERMS):
        tags.append('adverse_signal')

    if 'versus' in source_query or 'comparison' in source_query or 'sheet' in source_query and ('particulate' in source_query or 'powdered' in source_query or 'micronized' in source_query):
        comparison_relevance = 'high'
        directness = 'direct'
        if polarity == 'Support':
            evidence_role = 'direct_comparison_support'
        elif polarity in ('Counter', 'Limiting'):
            evidence_role = 'direct_comparison_limit'
        else:
            evidence_role = 'irrelevant'
        bridge_type = 'format-dependent comparison'
        proxy_only = 'false'
    elif any(x in source_query for x in ['recruitment', 'infiltration', 'remodeling', 'degradation', 'host integration', 'macrophage']):
        comparison_relevance = 'medium'
        directness = 'semi-direct'
        evidence_role = 'bridge_support' if polarity == 'Support' else 'bridge_limit'
        bridge_type = 'format-dependent remodeling'
        proxy_only = 'false'
    else:
        comparison_relevance = 'low'
        directness = 'proxy'
        evidence_role = 'proxy_support' if polarity == 'Support' else 'proxy_limit'
        bridge_type = 'fragment signaling plausibility'
        proxy_only = 'true'
    return polarity, tags, s, c, evidence_role, comparison_relevance, directness, bridge_type, proxy_only


def write_csv(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ['PMID', 'Title', 'Year', 'provenance', 'polarity', 'support_score', 'counter_score', 'secondary_tags', 'evidence_role', 'comparison_relevance', 'directness_to_core_claim', 'bridge_support_type', 'proxy_only_flag']
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def main():
    rows = json.loads(DEDUP.read_text(encoding='utf-8'))
    support_rows, counter_rows = [], []
    counts = {'Support': 0, 'Limiting': 0, 'Counter': 0, 'Irrelevant': 0}
    for r in rows:
        polarity, tags, s, c, evidence_role, comparison_relevance, directness, bridge_type, proxy_only = classify(r)
        counts[polarity] += 1
        out = {
            'PMID': r.get('PMID', ''),
            'Title': r.get('Title', ''),
            'Year': r.get('Year', ''),
            'provenance': r.get('provenance', ''),
            'polarity': polarity,
            'support_score': s,
            'counter_score': c,
            'secondary_tags': ';'.join(tags),
            'evidence_role': evidence_role,
            'comparison_relevance': comparison_relevance,
            'directness_to_core_claim': directness,
            'bridge_support_type': bridge_type,
            'proxy_only_flag': proxy_only
        }
        if polarity == 'Support':
            support_rows.append(out)
        elif polarity in ('Counter', 'Limiting'):
            counter_rows.append(out)
    write_csv(SUPPORT_CSV, support_rows)
    write_csv(COUNTER_CSV, counter_rows)
    REPORT.write_text(
        '# Polarity Screening Report\n\n'
        + '\n'.join(f'- {k}: {v}' for k, v in counts.items())
        + f'\n\n- support_rows: {len(support_rows)}\n- counter_rows: {len(counter_rows)}\n',
        encoding='utf-8'
    )
    print(json.dumps({'counts': counts, 'support_rows': len(support_rows), 'counter_rows': len(counter_rows)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
