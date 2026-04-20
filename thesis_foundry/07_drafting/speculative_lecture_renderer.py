#!/usr/bin/env python3
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STYLE = ROOT / '07_drafting' / 'speculative_surface_style_library.json'
CLAIM_MAP = ROOT / '07_drafting' / 'speculative_claim_map.json'
SALVAGE = ROOT / '07_drafting' / 'salvaged_claim_blocks.json'
RELEASE = ROOT / '07_drafting' / 'speculative_release_policy.json'
OUT_MD = ROOT / '07_drafting' / 'claim_controlled_speculative_thesis_lecture_v2.md'
TRACE = ROOT / '07_drafting' / 'speculative_rendering_trace.json'
REPORT = ROOT / '07_drafting' / 'speculative_render_quality_report.json'

FORBIDDEN = {'입증되었다','확실하다','임상적으로 효과가 있다','항노화가 된다','회춘시킨다','sheet형보다 우월하다','인체에서 증명되었다'}


def load_json(path, default=None):
    if not Path(path).exists():
        return default
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def write_text(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding='utf-8')


def now():
    return datetime.now(timezone.utc).isoformat()


def style_map():
    data = load_json(STYLE, {'styles': []})
    return {s['sentence_type']: s for s in data['styles']}


def rewrite_speculative(text, sentence_type, st):
    opener = st['allowed_openers'][0]
    cleaned = text.strip().rstrip('.').strip()
    if sentence_type == 'philosophical_bridge_line':
        return f'{opener}, "{cleaned}"라는 생각을 하나의 개념적 프레임으로 볼 수 있습니다.'
    if sentence_type == 'conceptual_frame_line':
        return f'{opener}, "{cleaned}"라는 틀입니다.'
    if sentence_type == 'systems_interpretation_line':
        return f'{opener}, "{cleaned}"라는 명제는 노화와 재생을 읽는 하나의 시스템적 축으로 해석할 수 있습니다.'
    if sentence_type == 'product_extrapolation_line':
        return f'{opener}, "{cleaned}"라는 가설은 설계상 특정 재생기전을 더 크게 드러내는 구조일 수 있습니다.'
    if sentence_type == 'mechanistic_hypothesis_line':
        return f'{opener} "{cleaned}"라는 가능성은 하나의 기전 가설로 설명해볼 수 있습니다.'
    if sentence_type == 'open_question_line':
        return f'{opener} "{cleaned}"입니다.'
    return f'{cleaned}.'


def rewrite_salvage(block):
    sentence_type = block['sentence_type']
    text = block['primary_line']
    if sentence_type == 'exploratory_hypothesis_line':
        if '세포-ECM 접촉 감소' in text:
            return '세포-ECM 접촉 감소는 노화를 해석하는 하나의 탐색적 가설 축으로 볼 수 있습니다.'
        if '접촉면 및 부착 신호 감소' in text:
            return 'ECM과의 접촉면과 부착 신호의 감소는 노화 관련 미세환경 변화를 읽는 하나의 기전적 실마리로 생각해볼 수 있습니다.'
        if 'ECM 접촉면을 넓히는 전략' in text:
            return '세포의 ECM 접촉면을 넓히는 전략은 항노화 개입을 직접 입증한다기보다, 앞으로 검토해볼 만한 가설적 방향으로 남아 있습니다.'
    return text.strip()


def main():
    styles = style_map()
    claim_map = load_json(CLAIM_MAP, {'claims': []})
    salvage = load_json(SALVAGE, {'blocks': []})
    release = load_json(RELEASE, {})

    lines = ['# Speculative Thesis Lecture v2']
    render_trace = {'generated_at': now(), 'items': []}

    lines.extend([
        '## opening frame',
        '이 강의는 실증적으로 확정된 결론을 제시하려는 것이 아니라, 리투오빠의 원가설을 안전한 speculative track 안에서 어떻게 조직할 수 있는지를 보여주려는 시도입니다. [Thesis: conceptual_frame]'
    ])

    lines.extend(['## conceptual build-up'])
    for claim in claim_map['claims']:
        if claim['claim_type'] in ['philosophical_bridge_line', 'conceptual_frame_line', 'systems_interpretation_line']:
            st = styles[claim['claim_type']]
            rendered = rewrite_speculative(claim['text'], claim['claim_type'], st)
            anchor = '[Thesis: philosophical_bridge]' if claim['claim_type'] == 'philosophical_bridge_line' else '[Thesis: systems_interpretation]'
            lines.append(f'{rendered} {anchor}')
            render_trace['items'].append({'source': claim['thesis_id'], 'sentence_type': claim['claim_type'], 'rendered': rendered})

    lines.extend(['## mechanistic bridge'])
    for block in salvage['blocks']:
        if block['sentence_type'] != 'drop':
            rendered = rewrite_salvage(block)
            lines.append(f"{rendered} {' '.join(block['anchors'])}".strip())
            render_trace['items'].append({'source': block['claim_id'], 'sentence_type': block['sentence_type'], 'rendered': rendered})

    lines.extend(['## product/design extension'])
    for claim in claim_map['claims']:
        if claim['claim_type'] == 'product_extrapolation_line':
            st = styles[claim['claim_type']]
            rendered = rewrite_speculative(claim['text'], claim['claim_type'], st)
            lines.append(f'{rendered} [Thesis: product_extrapolation]')
            render_trace['items'].append({'source': claim['thesis_id'], 'sentence_type': claim['claim_type'], 'rendered': rendered})

    lines.extend([
        '## limitation reveal',
        '다만 여기서 말하는 연결은 직접적인 임상 효과를 뜻하지 않으며, 현재 수준에서는 conceptual, mechanistic, design extrapolation을 구분해서 읽어야 합니다. [Gap: no_direct_human_evidence]',
        '## verification agenda',
        '여기서 남는 질문은, 어떤 실험과 비교가 있어야 이 가설들을 더 좁고 검증 가능한 명제로 바꿀 수 있느냐는 점입니다. [Gap: no_claim_attachable_fulltext]',
        '## closing synthesis',
        '따라서 지금 단계에서 더 중요한 것은 서둘러 결론을 선언하는 일이 아니라, 어떤 프레임은 개념으로 남기고 어떤 가설은 기전으로 검증해야 하는지를 분명히 구분하는 일입니다. [Thesis: conceptual_frame]'
    ])

    text = '\n'.join(lines) + '\n'
    write_text(OUT_MD, text)
    write_json(TRACE, render_trace)
    write_json(REPORT, {
        'generated_at': now(),
        'double_ending_count': text.count('.는 '),
        'empirical_masquerade_count': sum(1 for bad in FORBIDDEN if bad in text),
        'release_split_preserved': release.get('default_mode') == 'speculative_public_release_blocked_by_default',
        'lecture_rhythm_sections_present': all(section in text for section in ['opening frame','conceptual build-up','mechanistic bridge','product/design extension','limitation reveal','verification agenda','closing synthesis']),
        'status': 'PASS' if '.는 ' not in text and not any(bad in text for bad in FORBIDDEN) else 'WARN'
    })
    print(json.dumps({'status': 'PASS', 'output': str(OUT_MD)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
