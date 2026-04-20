#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '13_presentation_grade_original_draft'
NUMBERED = OUT / 'numbered_presentation_lecture_main.md'
PLACEHOLDER_MAP = OUT / 'citation_placeholder_map.json'
PLACEHOLDER_RULES = [
    ('S003', 'ecm-structural-order'),
    ('S006', 'ecm-order-vs-extract'),
    ('S010', 'life-entropy-lineage'),
    ('S012', 'cell-ecm-signaling'),
    ('S018', 'comparative-structure-preservation'),
    ('S021', 'counter-clinical-proof-gap'),
]


def now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    lines = NUMBERED.read_text(encoding='utf-8').splitlines()
    rule_map = {sid: label for sid, label in PLACEHOLDER_RULES}
    items = []
    out_lines = []
    for line in lines:
        updated = line
        for sid, label in rule_map.items():
            if line.startswith(f'[{sid}]'):
                placeholder = f'[CITATION_NEEDED:{label}]'
                if placeholder not in updated:
                    updated = f'{updated} {placeholder}'
                    items.append({'sentence_id': sid, 'placeholder': placeholder, 'reason': 'support_required_not_yet_bound'})
        out_lines.append(updated)
    NUMBERED.write_text('\n'.join(out_lines) + '\n', encoding='utf-8')
    write_json(PLACEHOLDER_MAP, {'generated_at': now(), 'items': items})
    print(json.dumps({'status': 'PASS', 'placeholder_count': len(items)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
