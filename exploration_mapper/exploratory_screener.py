#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CORPUS = ROOT / '03_harvest' / 'corpus_tiered.json'
OUT = ROOT / '04_screening' / 'exploration_scored.json'


def score_item(item):
    text = (item.get('Title', '') + ' ' + item.get('Abstract', '')).lower()
    score = 0
    if 'extracellular matrix' in text or 'ecm' in text:
        score += 2
    if 'aging' in text or 'longevity' in text:
        score += 2
    if 'skin' in text or 'fibroblast' in text or 'matrix' in text:
        score += 1
    if item.get('tier') == 'Tier 1':
        score += 2
    elif item.get('tier') == 'Tier 2':
        score += 1
    return score


def main():
    rows = json.loads(CORPUS.read_text(encoding='utf-8'))
    out = []
    for r in rows:
        out.append({**r, 'exploration_score': score_item(r)})
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'scored_items': len(out)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
