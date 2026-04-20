#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft' / 'master_deepening'
SEED1 = OUT / 'seed_draft_01.md'
SEED2 = OUT / 'seed_draft_02.md'
BUNDLE = OUT / 'seed_draft_intake_bundle.json'


def now():
    return datetime.now(timezone.utc).isoformat()


def read_text(path):
    return path.read_text(encoding='utf-8') if path.exists() else ''


def paragraph_stats(text):
    paras = [p.strip() for p in text.split('\n\n') if p.strip()]
    return {
        'paragraph_count': len(paras),
        'word_count': len(text.split()),
        'paragraphs': paras,
    }


def main():
    t1 = read_text(SEED1)
    t2 = read_text(SEED2)
    bundle = {
        'generated_at': now(),
        'seed_01': {'path': str(SEED1), **paragraph_stats(t1)},
        'seed_02': {'path': str(SEED2), **paragraph_stats(t2)},
        'usable': bool(t1.strip()) and bool(t2.strip())
    }
    BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    BUNDLE.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'status': 'PASS', 'usable': bundle['usable']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
