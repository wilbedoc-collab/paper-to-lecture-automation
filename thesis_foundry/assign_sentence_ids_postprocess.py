#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '13_presentation_grade_original_draft'
MAIN = OUT / 'presentation_lecture_main.md'
NUMBERED = OUT / 'numbered_presentation_lecture_main.md'
INDEX = OUT / 'sentence_index_map_postdraft.json'


def now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def split_sentences(paragraph):
    parts = re.split(r'(?<=[.!?])\s+', paragraph.strip())
    return [part.strip() for part in parts if part.strip()]


def main():
    text = MAIN.read_text(encoding='utf-8').strip()
    paragraphs = [p.strip() for p in text.split('\n') if p.strip()]
    numbered_lines = []
    items = []
    sid = 1
    for pidx, para in enumerate(paragraphs, start=1):
        for sentence in split_sentences(para):
            sentence_id = f'S{sid:03d}'
            numbered_lines.append(f'[{sentence_id}] {sentence}')
            items.append({'sentence_id': sentence_id, 'paragraph_id': f'P{pidx:02d}', 'sentence_text': sentence})
            sid += 1
    if not items:
        raise SystemExit('BLOCKED: numbering_failed_empty_sentence_map')
    NUMBERED.write_text('\n'.join(numbered_lines) + '\n', encoding='utf-8')
    write_json(INDEX, {'generated_at': now(), 'sentence_count': len(items), 'items': items})
    print(json.dumps({'status': 'PASS', 'sentence_count': len(items)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
