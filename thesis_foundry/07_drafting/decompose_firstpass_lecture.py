#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / '07_drafting' / 'macminibot_firstpass_lecture_v1.md'
OUT = ROOT / '07_drafting' / 'macminibot_firstpass_sentence_map.json'


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def detect_claim_nature(line):
    if '엔트로피' in line:
        return 'philosophical', 'visionary'
    if '설계' in line or 'micronized' in line:
        return 'product_extrapolation', 'conjectural'
    if '질문' in line or '검증' in line:
        return 'rhetorical', 'conjectural'
    if '기전' in line or 'ECM' in line or '세포' in line:
        return 'mechanistic', 'plausible'
    return 'conceptual', 'conjectural'


def detect_role(section, line):
    if '질문' in line or '검증' in line:
        return 'verification_agenda'
    if '다만' in line or '한계' in line:
        return 'limitation'
    if section == 'opening':
        return 'opening_hook'
    if section == 'closing':
        return 'closing'
    if '기전' in line or 'ECM' in line:
        return 'mechanism_bridge'
    return 'thesis_core'


def main():
    if not SRC.exists():
        raise SystemExit('missing macminibot_firstpass_lecture_v1.md')
    text = SRC.read_text(encoding='utf-8')
    section = 'opening'
    items = []
    sid = 1
    for line in text.splitlines():
        t = line.strip()
        if not t:
            continue
        if t.startswith('#'):
            continue
        if '따라서' in t:
            section = 'closing'
        nature, epi = detect_claim_nature(t)
        items.append({
            'sentence_id': f'S{sid:03d}',
            'section': section,
            'sentence_text': t,
            'sentence_role': detect_role(section, t),
            'claim_nature': nature,
            'epistemic_status': epi
        })
        sid += 1
    write_json(OUT, items)
    print(json.dumps({'status': 'PASS', 'sentence_count': len(items)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
