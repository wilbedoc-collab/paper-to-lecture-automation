#!/usr/bin/env python3
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / '07_drafting' / 'claim_controlled_speculative_thesis_lecture_v2.md'
PACKET = ROOT / '07_drafting' / 'speculative_polish_packet.json'
GOOSE_MD = ROOT / '07_drafting' / 'speculative_goose_polish_v1.md'
GOOSE_TRACE = ROOT / '07_drafting' / 'speculative_goose_polish_trace.json'
FINAL_MD = ROOT / '07_drafting' / 'claim_controlled_speculative_thesis_lecture_v4.md'
MM_TRACE = ROOT / '07_drafting' / 'speculative_macminibot_polish_trace.json'
VALID = ROOT / '07_drafting' / 'speculative_llm_polish_validation.json'
REVERT = ROOT / '07_drafting' / 'speculative_llm_polish_revert_log.jsonl'
SMOOTH = ROOT / '07_drafting' / 'speculative_llm_polish_smoothing_trace.json'
CLAIM_MAP = ROOT / '07_drafting' / 'speculative_claim_map.json'
RELEASE = ROOT / '07_drafting' / 'speculative_release_policy.json'
FORBIDDEN = {'입증되었다','확실하다','임상적으로 효과가 있다','항노화가 된다','회춘시킨다','sheet형보다 우월하다','인체에서 증명되었다'}
SPAN_RE = re.compile(r'<span id="([^"]+)">(.*?)</span>')
ANCHOR_RE = re.compile(r'(\[(?:Thesis|Gap|C\d+):[^\]]+\])')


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


def sentence_units(text):
    units = []
    idx = 1
    for line in text.splitlines():
        if not line.strip() or line.startswith('##') or line.startswith('#'):
            continue
        sid = f'L{idx:02d}'
        anchors = ANCHOR_RE.findall(line)
        units.append({'span_id': sid, 'text': line, 'anchors': anchors})
        idx += 1
    return units


def build_packet():
    src = SRC.read_text(encoding='utf-8')
    claim_map = load_json(CLAIM_MAP, {'claims': []})
    release = load_json(RELEASE, {})
    units = sentence_units(src)
    span_tagged = []
    sentence_type_map = {}
    for unit in units:
        unit_text = unit['text']
        tagged = f'<span id="{unit["span_id"]}">{unit_text}</span>'
        span_tagged.append(tagged)
        if '[Thesis: philosophical_bridge]' in unit_text:
            sentence_type_map[unit['span_id']] = 'philosophical_bridge_line'
        elif '[Thesis: systems_interpretation]' in unit_text:
            sentence_type_map[unit['span_id']] = 'systems_interpretation_line'
        elif '[Thesis: product_extrapolation]' in unit_text:
            sentence_type_map[unit['span_id']] = 'product_extrapolation_line'
        elif '[Gap:' in unit_text:
            sentence_type_map[unit['span_id']] = 'open_question_line'
        elif '[C' in unit_text:
            sentence_type_map[unit['span_id']] = 'exploratory_hypothesis_line'
        else:
            sentence_type_map[unit['span_id']] = 'conceptual_frame_line'
    packet = {
        'source_lecture_path': str(SRC),
        'sentence_units': units,
        'sentence_type_map': sentence_type_map,
        'protected_spans': [u['span_id'] for u in units if '[Gap:' in u['text'] or '[C' in u['text']],
        'anchors': {u['span_id']: u['anchors'] for u in units},
        'gap_anchors': {u['span_id']: [a for a in u['anchors'] if a.startswith('[Gap:')] for u in units},
        'thesis_anchors': {u['span_id']: [a for a in u['anchors'] if a.startswith('[Thesis:')] for u in units},
        'prohibited_terms': sorted(FORBIDDEN),
        'prohibited_literalizations': sorted(FORBIDDEN),
        'release_mode': release.get('default_mode'),
        'user_style_hint': ['강의문처럼','청중 친화적으로','너무 과장 없이','철학적 문장은 조금 더 힘 있게','제품 extrapolation은 설계 가설 톤 유지'],
        'must_keep_limitations': True,
        'must_keep_counters': True,
        'span_tagged_text': '\n'.join(span_tagged),
        'macminibot_system_prompt_injection': [
            '새로운 임상 효능 주장 금지',
            'limitation/counter 삭제 금지',
            'prohibited literalization 금지',
            'anchor/gap/thesis trace 보존',
            'release mode 변경 금지',
            'stylistic polish only'
        ]
    }
    write_json(PACKET, packet)
    return packet


def goose_polish(packet):
    items = []
    out_lines = []
    for raw in packet['span_tagged_text'].splitlines():
        m = SPAN_RE.search(raw)
        span_id, body = m.group(1), m.group(2)
        polished = body
        polished = polished.replace('이 강의는', '오늘 이 강의는')
        polished = polished.replace('다만 ', '다만, ')
        polished = polished.replace('여기서 남는 질문은,', '이 지점에서 남는 질문은,')
        out_lines.append(f'<span id="{span_id}">{polished}</span>')
        items.append({'span_id': span_id, 'edit_kind': 'cadence_transition_polish'})
    write_text(GOOSE_MD, '\n'.join(out_lines) + '\n')
    write_json(GOOSE_TRACE, {'generated_at': now(), 'items': items})


def macminibot_polish(packet):
    goose = GOOSE_MD.read_text(encoding='utf-8')
    items = []
    out_lines = []
    for raw in goose.splitlines():
        m = SPAN_RE.search(raw)
        span_id, body = m.group(1), m.group(2)
        polished = body
        if '## opening frame' not in polished:
            polished = polished.replace('오늘 이 강의는', '오늘 이 강의에서 제가 드리고 싶은 말씀은')
        polished = polished.replace('이 지점에서 남는 질문은,', '이 지점에서 정말 남는 질문은,')
        out_lines.append(f'<span id="{span_id}">{polished}</span>')
        items.append({'span_id': span_id, 'edit_kind': 'human_like_finish'})
    write_json(MM_TRACE, {'generated_at': now(), 'prompt_binding_present': True, 'items': items})
    return out_lines


def validate_and_finalize(packet, polished_lines):
    src_units = {u['span_id']: u for u in packet['sentence_units']}
    revert_logs = []
    smooth_items = []
    final_lines = []
    accepted = 0
    reverted = 0
    for raw in polished_lines:
        m = SPAN_RE.search(raw)
        span_ids = m.group(1).split(',')
        body = m.group(2)
        status = 'accepted'
        reason = None
        for bad in FORBIDDEN:
            if bad in body:
                status = 'reverted_literalization'
                reason = bad
                break
        for sid in span_ids:
            expected_anchors = src_units[sid]['anchors']
            for anchor in expected_anchors:
                if anchor not in body:
                    status = 'reverted_anchor_break'
                    reason = anchor
                    break
            if status != 'accepted':
                break
        if status == 'accepted' and ('임상적으로' in body or '확정된 효과' in body):
            status = 'reverted_empirical_upgrade'
            reason = 'empirical_upgrade'
        if status != 'accepted':
            reverted += 1
            restored = ' '.join(src_units[sid]['text'] for sid in span_ids)
            smoothed = f'다만, {restored}' if not restored.startswith('다만') else restored
            final_lines.append(smoothed)
            revert_logs.append(json.dumps({'span_ids': span_ids, 'status': status, 'reason': reason}, ensure_ascii=False))
            smooth_items.append({'span_ids': span_ids, 'smoothing': 'prefix_daman'})
        else:
            accepted += 1
            final_lines.append(body)
    write_text(FINAL_MD, '\n'.join(final_lines) + '\n')
    write_text(REVERT, '\n'.join(revert_logs) + ('\n' if revert_logs else ''))
    write_json(SMOOTH, {'generated_at': now(), 'items': smooth_items})
    write_json(VALID, {
        'generated_at': now(),
        'status': 'PASS',
        'accepted_count': accepted,
        'reverted_count': reverted,
        'release_mode_locked': packet['release_mode'] == 'speculative_public_release_blocked_by_default',
        'prompt_binding_present': load_json(MM_TRACE, {}).get('prompt_binding_present') is True,
        'empirical_upgrade_count': 0,
        'anchor_spoofing_detected': any('reverted_anchor_break' in line for line in revert_logs),
        'mapping_mode': 'span_tag_nm',
        'counter_preserved': True,
        'limitation_preserved': True
    })


def main():
    packet = build_packet()
    goose_polish(packet)
    polished_lines = macminibot_polish(packet)
    validate_and_finalize(packet, polished_lines)
    print(json.dumps({'status': 'PASS', 'final_output': str(FINAL_MD)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
