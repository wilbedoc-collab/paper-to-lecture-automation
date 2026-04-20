#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '13_presentation_grade_original_draft'
STRUCTURE = OUT / 'original_lecture_structure_map.json'
VALID = OUT / 'adaptive_structure_gate_validation.json'
REQUIRED_EQUIVALENTS = {'opening', 'thesis', 'body', 'counter', 'conclusion'}


def now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    structure = json.loads(STRUCTURE.read_text(encoding='utf-8'))
    equivalents = {section['required_equivalent'] for section in structure['sections']}
    missing = sorted(REQUIRED_EQUIVALENTS - equivalents)
    adaptive_used = structure.get('adaptive_structure_used', False)
    orchestrator_review_required = adaptive_used and bool(missing)
    status = 'FAIL' if missing else 'PASS'
    write_json(VALID, {
        'generated_at': now(),
        'status': status,
        'adaptive_structure_used': adaptive_used,
        'required_equivalents_present': sorted(equivalents),
        'missing_equivalents': missing,
        'orchestrator_review_required': orchestrator_review_required,
    })
    print(json.dumps({'status': status, 'missing': missing}, ensure_ascii=False))


if __name__ == '__main__':
    main()
