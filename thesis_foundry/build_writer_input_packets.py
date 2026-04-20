#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft'
TOPIC = ROOT / '01_intake' / 'topic_spec.json'
RETRIEVAL = ROOT / '03_retrieval' / 'claim_retrieval_summary.json'
EVIDENCE = ROOT / '04_evidence' / 'evidence_cards.json'


def now():
    return datetime.now(timezone.utc).isoformat()


def load_json(path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def build_logic_seed(thesis):
    return {
        'core_mechanisms': [
            '세포는 ECM과의 접착을 통해 위치와 행동을 해석한다',
            'integrin-focal adhesion-mechanotransduction 축이 기능적 인터페이스를 구성한다',
            'ECM 질서 붕괴는 세포 기능 저하와 재생 능력 저하로 이어질 수 있다',
            '노화는 결과 현상 이전에 세포-환경 관계 약화로 읽을 수 있다'
        ],
        'clinical_translation_points': [
            '구조 보정만으로는 설명되지 않는 인상 회복 차이가 있다',
            '안와주위 항노화는 기능 회복과 구조 보정을 분리해 볼 필요가 있다',
            '환자 설명에서 재생과 관계 회복의 언어가 유용할 수 있다'
        ],
        'comparison_axes': [
            '더 채우는가 vs 더 연결시키는가',
            '구조적 교정 vs 기능적 회복',
            '공간 점유 vs 인터페이스 회복'
        ],
        'counter_points': [
            'direct human evidence는 아직 부족하다',
            '접촉면 개념은 정량화가 어렵다'
        ],
        'anti_overclaim_note': '기전적 정합성을 임상 확정으로 올려 말하지 말 것'
    }


def build_raw_evidence_packet(evidence_cards):
    items = []
    for card in evidence_cards[:4]:
        items.append({
            'title': card.get('title') or card.get('source_id'),
            'short_finding': card.get('short_finding') or card.get('source_id'),
            'mechanism_point': card.get('directness_guess'),
            'comparison_point': card.get('direction_guess')
        })
    return items


def main():
    topic = load_json(TOPIC, {}) or {}
    retrieval = load_json(RETRIEVAL, []) or []
    evidence = load_json(EVIDENCE, []) or []
    thesis = topic.get('normalized_topic', {}).get('ko') or topic.get('main_thesis') or ''
    logic_seed = build_logic_seed(thesis)
    raw_packet = build_raw_evidence_packet(evidence)

    packets = {
        'writer_input_packet_thesis_only.json': {
            'generated_at': now(),
            'arm': 'thesis_only',
            'thesis_text': thesis
        },
        'writer_input_packet_logic_seed.json': {
            'generated_at': now(),
            'arm': 'thesis_plus_logic_seed',
            'thesis_text': thesis,
            'logic_seed': logic_seed
        },
        'writer_input_packet_logic_seed_audience.json': {
            'generated_at': now(),
            'arm': 'thesis_plus_logic_seed_plus_audience',
            'thesis_text': thesis,
            'logic_seed': logic_seed,
            'audience': {
                'type': '동료 전문의',
                'context': '학회 발표',
                'topic_context': '안와주위 항노화 강의'
            }
        },
        'writer_input_packet_raw_evidence.json': {
            'generated_at': now(),
            'arm': 'thesis_plus_raw_evidence_packet',
            'thesis_text': thesis,
            'raw_evidence_packet': raw_packet
        },
        'writer_input_packet_logic_seed_title.json': {
            'generated_at': now(),
            'arm': 'thesis_plus_logic_seed_plus_title',
            'thesis_text': thesis,
            'logic_seed': logic_seed,
            'title': '노화는 관계의 붕괴이고, 회복은 인터페이스의 복원이다'
        }
    }

    for name, payload in packets.items():
        write_json(OUT / name, payload)

    print(json.dumps({'status': 'PASS', 'packet_count': len(packets)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
