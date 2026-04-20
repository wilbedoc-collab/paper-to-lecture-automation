#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '13_presentation_grade_original_draft'
CHUNKS = OUT / 'original_lecture_section_chunks.json'
MAIN = OUT / 'presentation_lecture_main.md'
STITCH = OUT / 'original_lecture_stitch_log.json'
EXPECTED = [
    'opening',
    'concept_framing',
    'thesis_declaration',
    'mechanism_theory',
    'evidence_comparison',
    'counter_reversal',
    'conclusion',
]


def now():
    return datetime.now(timezone.utc).isoformat()


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def coherence_pass(text):
    replacements = [
        (
            '그리고 이런 관점의 변화는 단순한 수사에 머무는 것이 아니라, 앞으로 어떤 비교 실험을 설계하고 어떤 임상 해석을 붙여야 하는지까지 다시 정렬하게 만드는 출발점이 됩니다.',
            '그리고 이런 관점의 변화는 단순한 수사에 머무는 것이 아니라, 앞으로 어떤 비교 실험을 설계하고 어떤 임상 해석을 붙여야 하는지까지 다시 정리하게 만드는 출발점이 됩니다.'
        )
    ]
    out = text
    actions = []
    for old, new in replacements:
        if old in out:
            out = out.replace(old, new)
            actions.append({'type': 'coherence_replace', 'old': old, 'new': new})
    return out, actions


def main():
    data = load_json(CHUNKS)
    items = data['items']
    observed = [item['chunk_id'] for item in items if item['status'] == 'generated_and_appended']
    missing = [chunk for chunk in EXPECTED if chunk not in observed]
    if missing:
        raise SystemExit(f'BLOCKED: missing chunks {missing}')
    stitched = '\n\n'.join(item['text'].strip() for item in sorted(items, key=lambda x: x['order'])) + '\n'
    final_text, actions = coherence_pass(stitched)
    MAIN.write_text(final_text, encoding='utf-8')
    write_json(STITCH, {
        'generated_at': now(),
        'chunked_generation_used': True,
        'expected_chunk_ids': EXPECTED,
        'observed_chunk_ids': observed,
        'missing_chunks': missing,
        'final_write_allowed': len(missing) == 0,
        'coherence_pass_executed': True,
        'coherence_actions': actions,
    })
    print(json.dumps({'status': 'PASS', 'coherence_actions': len(actions)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
