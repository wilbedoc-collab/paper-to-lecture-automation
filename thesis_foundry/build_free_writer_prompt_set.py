#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft' / 'free_writer_prompt_set.json'
TOPIC = ROOT / '01_intake' / 'topic_spec.json'


def now():
    return datetime.now(timezone.utc).isoformat()


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}


def main():
    topic = load_json(TOPIC)
    thesis = topic.get('normalized_topic', {}).get('ko') or topic.get('main_thesis') or ''
    shared = [
        '발표문으로 쓸 것',
        '리투오빠 페르소나를 유지할 것',
        '최대한 자연스럽고 길게 심화할 것',
        '과장된 확정은 피하되 글의 압력은 유지할 것',
        '참고 자료 내용을 복사하지 말 것'
    ]
    prompts = {
        'generated_at': now(),
        'thesis_text': thesis,
        'shared_constraints': shared,
        'variants': [
            {'id': 'A', 'name': 'declarative_pressure', 'prompt': f'{thesis}를 주제로, 강한 선언과 재정의를 중심으로 발표문 원본을 길게 쓰라. 청중이 기존 관점을 버리고 새 기준을 받아들이게 만들어라.'},
            {'id': 'B', 'name': 'mechanism_deepening', 'prompt': f'{thesis}를 주제로, 기전을 계속 파고들며 논리를 심화하는 발표문 원본을 길게 쓰라. 세포-ECM 관계와 기전 설명을 최대한 깊게 밀어라.'},
            {'id': 'C', 'name': 'clinical_persuasion', 'prompt': f'{thesis}를 주제로, 동료 전문의를 설득하는 임상 발표문 원본을 길게 쓰라. 임상적 의미와 환자 설명 가능성을 강하게 살려라.'},
            {'id': 'D', 'name': 'counter_recovery', 'prompt': f'{thesis}를 주제로, 반론과 한계를 먼저 충분히 받고 다시 회수하는 발표문 원본을 길게 쓰라. 과장 없이도 강한 글을 만들어라.'},
            {'id': 'E', 'name': 'free_longform', 'prompt': f'{thesis}를 주제로, 규약감 없이 가장 자연스럽고 길게 심화되는 발표문 원본을 쓰라. 기승전결은 자연스럽게 생기게 하라.'}
        ]
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(prompts, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'status': 'PASS', 'path': str(OUT), 'variant_count': len(prompts['variants'])}, ensure_ascii=False))


if __name__ == '__main__':
    main()
