#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft' / 'master_deepening'
UPGRADED = OUT / 'upgraded_lecture_manuscript.md'
INDEX = OUT / 'runtime_sentence_index_map.json'
SUPPORT = OUT / 'runtime_sentence_support_matrix.json'


def now():
    return datetime.now(timezone.utc).isoformat()


def read_text(path):
    return path.read_text(encoding='utf-8') if path.exists() else ''


def split_sentences(text):
    text = text.replace('\n', ' ')
    parts = re.split(r'(?<=[.!?])\s+|(?<=[다요])\s+', text)
    return [p.strip() for p in parts if p.strip()]


def classify(sentence):
    if any(x in sentence for x in ['Varani', 'Qin', 'Lukjanenko', 'Schüler', 'Sun', 'Yao', 'Selman', 'Pardo', 'α11β1']):
        return 'paper_anchored'
    if any(x in sentence for x in ['기전', 'mechanotransduction', 'integrin', 'TGF-β', 'MMP-1']):
        return 'mechanistic'
    if any(x in sentence for x in ['하지만', '한계', '직접 증거', 'stiff']):
        return 'caveat'
    return 'general'


def main():
    text = read_text(UPGRADED)
    sentences = split_sentences(text)
    index_items = []
    support_items = []
    for i, sentence in enumerate(sentences, start=1):
        sid = f'S{i:03d}'
        kind = classify(sentence)
        index_items.append({'sentence_id': sid, 'sentence_text': sentence})
        support_items.append({'sentence_id': sid, 'support_class': kind})
    INDEX.write_text(json.dumps({'generated_at': now(), 'items': index_items}, ensure_ascii=False, indent=2), encoding='utf-8')
    SUPPORT.write_text(json.dumps({'generated_at': now(), 'items': support_items}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'status': 'PASS', 'sentences': len(index_items)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
