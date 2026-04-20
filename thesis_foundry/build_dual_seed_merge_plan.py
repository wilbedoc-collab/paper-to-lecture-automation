#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft' / 'master_deepening'
BUNDLE = OUT / 'seed_draft_intake_bundle.json'
PLAN = OUT / 'dual_seed_merge_plan.json'
MERGED = OUT / 'preserve_first_merged_seed.md'


def now():
    return datetime.now(timezone.utc).isoformat()


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}


def choose(bundle):
    p1 = bundle.get('seed_01', {}).get('paragraphs', [])
    p2 = bundle.get('seed_02', {}).get('paragraphs', [])
    opening = p1[0] if p1 else ''
    closing = p1[-1] if p1 else ''
    if p2:
        if len(p2[0]) > len(opening):
            opening = p2[0]
        if len(p2[-1]) > len(closing):
            closing = p2[-1]
    body = []
    if p1:
        body.extend(p1[1:-1] if len(p1) > 2 else p1[1:])
    if p2:
        body.extend(p2[1:-1] if len(p2) > 2 else p2[1:])
    return opening, body, closing


def main():
    bundle = load_json(BUNDLE)
    opening, body, closing = choose(bundle)
    merged_text = '\n\n'.join([x for x in [opening, *body, closing] if x.strip()])
    MERGED.write_text(merged_text + '\n', encoding='utf-8')
    plan = {
        'generated_at': now(),
        'opening_source': 'longer_opening_selected_between_seed_01_and_seed_02',
        'body_strategy': 'preserve_first_concat_body_blocks',
        'closing_source': 'longer_closing_selected_between_seed_01_and_seed_02',
        'merged_seed_path': str(MERGED)
    }
    PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'status': 'PASS', 'merged_seed_path': str(MERGED)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
