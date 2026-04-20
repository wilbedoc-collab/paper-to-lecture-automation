#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LECTURE = ROOT / '08_sentence_deepening' / 'lecture_patch_applied.md'
BIB = ROOT / '08_sentence_deepening' / 'bibliography_manifest.json'
MAP = ROOT / '08_sentence_deepening' / 'citation_remap.json'


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def parse_citation_token(body):
    values = []
    for part in [x.strip() for x in body.split(',') if x.strip()]:
        if '-' in part:
            a, b = [int(x.strip()) for x in part.split('-', 1)]
            if a >= b:
                raise ValueError('invalid_range')
            values.extend(range(a, b + 1))
        else:
            values.append(int(part))
    if values != sorted(set(values)):
        raise ValueError('non_canonical_or_duplicate')
    return values


def compact(values):
    if not values:
        return ''
    ranges = []
    start = prev = values[0]
    for n in values[1:]:
        if n == prev + 1:
            prev = n
            continue
        ranges.append(f'{start}-{prev}' if start != prev else str(start))
        start = prev = n
    ranges.append(f'{start}-{prev}' if start != prev else str(start))
    return ','.join(ranges)


def remap_text(text, remap):
    def repl(m):
        nums = parse_citation_token(m.group(1))
        mapped = sorted(set(remap.get(n, n) for n in nums))
        return '[' + compact(mapped) + ']'
    return re.sub(r'\[([0-9,\-\s]+)\]', repl, text)


def main():
    text = LECTURE.read_text(encoding='utf-8') if LECTURE.exists() else ''
    raw = sorted({n for body in re.findall(r'\[([0-9,\-\s]+)\]', text) for n in parse_citation_token(body)})
    remap = {old: i + 1 for i, old in enumerate(raw)}
    remapped_text = remap_text(text, remap)
    LECTURE.write_text(remapped_text, encoding='utf-8')
    manifest = {'anchors': list(remap.values()), 'remap': remap, 'entries': [{'anchor': v, 'citation': f'Reference {v}'} for v in remap.values()]}
    write_json(MAP, remap)
    write_json(BIB, manifest)
    print(json.dumps({'status': 'PASS', 'anchor_count': len(remap)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
