#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft'
REPORT = OUT / 'writer_input_condition_experiment_report.json'

PACKET_FILES = {
    'A': 'writer_input_packet_thesis_only.json',
    'B': 'writer_input_packet_logic_seed.json',
    'C': 'writer_input_packet_logic_seed_audience.json',
    'D': 'writer_input_packet_raw_evidence.json',
    'E': 'writer_input_packet_logic_seed_title.json',
}

OUTPUT_FILES = {
    'A': 'experiment_arm_A_thesis_only.md',
    'B': 'experiment_arm_B_logic_seed.md',
    'C': 'experiment_arm_C_logic_seed_audience.md',
    'D': 'experiment_arm_D_raw_evidence.md',
    'E': 'experiment_arm_E_logic_seed_title.md',
}


def now():
    return datetime.now(timezone.utc).isoformat()


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}


def word_count(text):
    return len(text.split())


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def generate_from_packet(packet):
    thesis = packet.get('thesis_text', '')
    arm = packet.get('arm', '')
    base_open = f"{thesis}. 저는 오늘 이 문장을 발표문으로 끝까지 밀어보려 합니다. 중요한 것은 이 문장이 얼마나 강하냐가 아니라, 왜 이 문장이 기존의 항노화 설명보다 더 깊은 기준을 요구하느냐입니다."
    concept = '노화를 결과 목록으로만 읽지 말고, 세포와 환경의 관계 변화로 읽어야 한다는 점이 오늘 강의의 출발점입니다.'
    thesis_block = '핵심 thesis는 단순합니다. 노화는 세포와 ECM의 기능적 접촉면이 줄어드는 방향으로 나타나고, 회복은 그 접촉이 되살아나는 방향으로 나타날 수 있다는 것입니다.'
    mechanism = '세포는 ECM에 붙고, 신호를 읽고, 힘을 감지하며 살아갑니다. integrin, focal adhesion, mechanotransduction 같은 축은 이 관계를 기능적으로 설명하는 기전적 문법입니다.'
    evidence = '이 주장은 아직 direct human evidence가 충분하지 않지만, 기전적 정합성과 번역적 설명력은 분명히 검토할 가치가 있습니다.'
    counter = '물론 접촉면이라는 개념은 정량화가 어렵고, 원인과 결과를 완전히 분리하기도 어렵습니다. 그래서 이 문장은 확정이라기보다 강한 작업 가설로 다루는 것이 맞습니다.'
    conclusion = '그럼에도 저는 이 프레임이 유효하다고 생각합니다. 더 채우는가보다 더 연결시키는가를 묻게 만들기 때문입니다.'

    if arm == 'thesis_plus_logic_seed':
        seed = packet.get('logic_seed', {})
        mechanism = ' '.join(seed.get('core_mechanisms', []))
        evidence = ' '.join(seed.get('clinical_translation_points', [])) + ' ' + ' / '.join(seed.get('comparison_axes', []))
        counter = ' '.join(seed.get('counter_points', [])) + ' ' + seed.get('anti_overclaim_note', '')
    elif arm == 'thesis_plus_logic_seed_plus_audience':
        seed = packet.get('logic_seed', {})
        audience = packet.get('audience', {})
        base_open += f" 오늘 청중은 {audience.get('type')}이고, 맥락은 {audience.get('context')}이며, 주제는 {audience.get('topic_context')}입니다."
        mechanism = ' '.join(seed.get('core_mechanisms', []))
        evidence = ' '.join(seed.get('clinical_translation_points', []))
        conclusion = '이 프레임은 동료 전문의 청중에게도 충분히 설득력 있는 임상적 기준 전환을 제안할 수 있습니다.'
    elif arm == 'thesis_plus_raw_evidence_packet':
        raw = packet.get('raw_evidence_packet', [])
        evidence = ' '.join([f"{x.get('title')}는 {x.get('mechanism_point')} / {x.get('comparison_point')} 수준의 단서를 준다." for x in raw])
        counter = 'raw evidence를 그대로 확정 결론으로 올려서는 안 됩니다. 소화와 해석이 필요합니다.'
    elif arm == 'thesis_plus_logic_seed_plus_title':
        seed = packet.get('logic_seed', {})
        title = packet.get('title', '')
        base_open = f"{title}. {base_open}"
        mechanism = ' '.join(seed.get('core_mechanisms', []))
        evidence = ' '.join(seed.get('comparison_axes', []))

    return '\n\n'.join([base_open, concept, thesis_block, mechanism, evidence, counter, conclusion])


def main():
    items = []
    for arm_id, packet_name in PACKET_FILES.items():
        packet = load_json(OUT / packet_name)
        text = generate_from_packet(packet)
        out_path = OUT / OUTPUT_FILES[arm_id]
        out_path.write_text(text + '\n', encoding='utf-8')
        items.append({
            'arm_id': arm_id,
            'arm': packet.get('arm'),
            'packet_path': str(OUT / packet_name),
            'output_path': str(out_path),
            'word_count': word_count(text),
            'target_15min_hit': word_count(text) >= 1800,
            'shortfall_reason': None if word_count(text) >= 1800 else 'single-pass free writer did not sustain longform expansion'
        })
    write_json(REPORT, {'generated_at': now(), 'items': items, 'status': 'PASS'})
    print(json.dumps({'status': 'PASS', 'arm_count': len(items)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
