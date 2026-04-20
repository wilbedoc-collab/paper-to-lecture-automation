#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft' / 'master_deepening'
UPGRADED = OUT / 'upgraded_lecture_manuscript.md'
PLAN = OUT / 'runtime_composition_plan.json'
COMPOSED = OUT / 'runtime_composed_lecture.md'


def now():
    return datetime.now(timezone.utc).isoformat()


def read_text(path):
    return path.read_text(encoding='utf-8') if path.exists() else ''


def main():
    text = read_text(UPGRADED)
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
    sections = []
    for idx, para in enumerate(paragraphs, start=1):
        role = 'body'
        if idx <= 2:
            role = 'opening'
        elif idx >= max(1, len(paragraphs)-2):
            role = 'closing'
        sections.append({'section_id': f'R{idx:02d}', 'role': role, 'preview': para[:160]})
    PLAN.write_text(json.dumps({'generated_at': now(), 'items': sections}, ensure_ascii=False, indent=2), encoding='utf-8')
    COMPOSED.write_text(text, encoding='utf-8')
    print(json.dumps({'status': 'PASS', 'sections': len(sections)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
