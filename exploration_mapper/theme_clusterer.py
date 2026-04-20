#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCORED = ROOT / '04_screening' / 'exploration_scored.json'
OUT = ROOT / '05_clusters' / '02_테마클러스터.json'


def label(item):
    text = (item.get('Title', '') + ' ' + item.get('Abstract', '')).lower()
    if 'aging' in text or 'longevity' in text:
        return 'ECM-노화연결'
    if 'skin' in text or 'fibroblast' in text:
        return '피부-미세환경'
    return '기초 ECM biology'


def main():
    rows = json.loads(SCORED.read_text(encoding='utf-8'))
    clusters = {}
    for r in rows:
        name = label(r)
        clusters.setdefault(name, []).append(r)
    out = []
    for name, items in clusters.items():
        out.append({
            'cluster_name': name,
            'description': f'{name} 관련 반복 주제',
            'representative_items': [i['Title'] for i in items[:3]],
            'tier_distribution': {
                'Tier 1': sum(1 for i in items if i['tier'] == 'Tier 1'),
                'Tier 2': sum(1 for i in items if i['tier'] == 'Tier 2')
            },
            'confidence_score': round(sum(i['exploration_score'] for i in items) / max(len(items), 1), 2),
            'relevance_to_main_topic': 'high' if len(items) >= 3 else 'medium'
        })
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'cluster_count': len(out)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
