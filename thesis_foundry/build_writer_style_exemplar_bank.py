#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft' / 'writer_style_exemplar_bank.json'
SOURCES = [
    Path('/Users/ahnbot/workspace/javis/Re2O brain_md/리투오초록들byAhn/안와주위항노화 최종본.md'),
    Path('/Users/ahnbot/workspace/javis/Re2O brain_md/리투오초록들byAhn/항노화학회지25 24호 원고 안봉균 수정.md'),
    Path('/Users/ahnbot/workspace/javis/Re2O brain_md/다른 글들/세포 부착 및 이동 촉진.md'),
]

BLOCK_PATTERNS = [
    r'<img[^>]*>', r'\|', r'^#{1,6}\s', r'\*\*표-\d+', r'\*\*그림-\d+',
    r'^[-=]{3,}$', r'삽화 제안', r'\bmedia/image', r'\bwidth:\d', r'\bheight:\d'
]

STYLE_MARKERS = {
    'declarative_opening': ['저는', '오늘', '핵심은', '중요한 것은'],
    'contrast_turn': ['반면', '하지만', '그렇지만', '오히려'],
    'redefinition': ['단순한', '아니다', '이 아니라'],
    'compression': ['즉', '결국', '따라서'],
    'mechanism_bridge': ['세포', 'ECM', 'integrin', '신호', '기전'],
    'clinical_translation': ['임상', '치료', '환자', '항노화'],
}

SENTENCE_ENDINGS = ['입니다.', '입니다', '입니다만', '합니다.', '합니다', '이다.', '이다', '됩니다.', '됩니다', '입니다.', '것입니다.', '생각합니다.']


def now():
    return datetime.now(timezone.utc).isoformat()


def clean_text(text):
    lines = []
    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            continue
        if any(re.search(p, s) for p in BLOCK_PATTERNS):
            continue
        s = re.sub(r'\*\*', '', s)
        s = re.sub(r'`+', '', s)
        s = re.sub(r'\[[^\]]*\]\([^\)]*\)', '', s)
        s = re.sub(r'<sup>.*?</sup>', '', s)
        s = re.sub(r'\s+', ' ', s).strip()
        if len(s) < 20:
            continue
        lines.append(s)
    return ' '.join(lines)


def split_sentences(text):
    parts = re.split(r'(?<=[.!?다])\s+', text)
    return [p.strip() for p in parts if p.strip()]


def is_complete_sentence(s):
    if len(s) < 28 or len(s) > 180:
        return False
    if s.count('(') != s.count(')'):
        return False
    if any(token in s for token in ['|', '<img', '그림-', '표-', '###', '##']):
        return False
    return any(s.endswith(end) for end in SENTENCE_ENDINGS)


def analyze(sentences):
    marker_counts = Counter()
    opening_patterns = Counter()
    ending_patterns = Counter()
    sentence_lengths = []

    for s in sentences:
        sentence_lengths.append(len(s.split()))
        for marker, keywords in STYLE_MARKERS.items():
            if any(k in s for k in keywords):
                marker_counts[marker] += 1
        first_two = ' '.join(s.split()[:2]) if len(s.split()) >= 2 else s
        opening_patterns[first_two] += 1
        for end in SENTENCE_ENDINGS:
            if s.endswith(end):
                ending_patterns[end] += 1
                break

    avg_len = round(sum(sentence_lengths) / len(sentence_lengths), 2) if sentence_lengths else 0
    return {
        'marker_counts': dict(marker_counts),
        'preferred_opening_phrases': [k for k, _ in opening_patterns.most_common(10)],
        'preferred_endings': [k for k, _ in ending_patterns.most_common(10)],
        'average_sentence_word_length': avg_len,
        'sentence_count_used': len(sentences),
        'style_rules': [
            '강한 선언으로 시작할 것',
            '반면/하지만/오히려로 대비축을 분명히 돌릴 것',
            '단순한 ~가 아니다 식의 재정의를 적극 사용할 것',
            '즉/결국/따라서로 논리를 압축할 것',
            '기전 설명 뒤에는 임상 번역 문장을 붙일 것',
            '문체 참고 원문의 내용을 복사하지 말고 패턴만 사용할 것'
        ]
    }


def main():
    sentences = []
    for path in SOURCES:
        if not path.exists():
            continue
        text = clean_text(path.read_text(encoding='utf-8'))
        for s in split_sentences(text):
            if is_complete_sentence(s):
                sentences.append(s)
    analysis = analyze(sentences)
    out = {
        'generated_at': now(),
        'source_count': len(SOURCES),
        'pattern_only': True,
        'content_fragments_removed': True,
        'style_analysis': analysis
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'status': 'PASS', 'path': str(OUT), 'sentence_count_used': analysis['sentence_count_used']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
