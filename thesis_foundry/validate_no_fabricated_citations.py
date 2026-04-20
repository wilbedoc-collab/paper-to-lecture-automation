#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '13_presentation_grade_original_draft'
NUMBERED = OUT / 'numbered_presentation_lecture_main.md'
PLACEHOLDER_MAP = OUT / 'citation_placeholder_map.json'
VALID = OUT / 'citation_integrity_validation.json'
FORBIDDEN_PATTERNS = [
    r'\\b[A-Z][a-z]+ et al\\.',
    r'\\b19\\d{2}\\b',
    r'\\b20\\d{2}\\b',
    r'\\bn\\s*=\\s*\\d+\\b',
    r'\\b\\d+(?:\\.\\d+)?%\\b',
    r'\\bp\\s*[<=>]\\s*0?\\.\\d+\\b',
]
REQUIRED_PLACEHOLDER_IDS = {'S003', 'S006', 'S010', 'S012', 'S018', 'S021'}


def now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    text = NUMBERED.read_text(encoding='utf-8')
    placeholder_map = json.loads(PLACEHOLDER_MAP.read_text(encoding='utf-8'))
    fabricated_hits = []
    for pattern in FORBIDDEN_PATTERNS:
        for match in re.finditer(pattern, text):
            fabricated_hits.append({'pattern': pattern, 'match': match.group(0)})
    logged_ids = {item['sentence_id'] for item in placeholder_map.get('items', [])}
    missing_placeholder_ids = sorted(REQUIRED_PLACEHOLDER_IDS - logged_ids)
    status = 'BLOCKED' if fabricated_hits or missing_placeholder_ids else 'PASS'
    write_json(VALID, {
        'generated_at': now(),
        'status': status,
        'no_fabricated_citation_or_numeric_claim': not fabricated_hits,
        'citation_placeholders_logged_when_needed': not missing_placeholder_ids,
        'fabricated_hits': fabricated_hits,
        'required_placeholder_sentence_ids': sorted(REQUIRED_PLACEHOLDER_IDS),
        'logged_placeholder_sentence_ids': sorted(logged_ids),
        'missing_placeholder_sentence_ids': missing_placeholder_ids,
    })
    print(json.dumps({'status': status, 'fabricated_hits': len(fabricated_hits), 'missing_placeholder_ids': missing_placeholder_ids}, ensure_ascii=False))


if __name__ == '__main__':
    main()
