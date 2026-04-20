import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
topic_path = ROOT / 'thesis_foundry' / '01_intake' / 'topic_spec.json'
backup = topic_path.read_text(encoding='utf-8') if topic_path.exists() else None
raw_author_theses = [
    {
        'text': 'decellulized ECM은 인체에 적용가능한 가장 엔트로피가 낮은 물질이다',
        'type': 'philosophical_bridge_line',
        'status': 'conjectural'
    },
    {
        'text': '생명활동은 엔트로피 증가에 저항하는 활동이다',
        'type': 'philosophical_bridge_line',
        'status': 'conceptual'
    },
    {
        'text': '노화는 세포와 ecm사이의 접촉면 감소로 나타나고 특히 ecm과 접촉면을 증가시키는 경우는 항노화로 나타난다',
        'type': 'systems_interpretation_line',
        'status': 'plausible'
    },
    {
        'text': 'micronized hADM은 sheet형 hADM에서 나타나는 모든 재생기전을 접촉면을 폭발적으로 증가시키는 방법으로 극대화한다',
        'type': 'product_extrapolation_line',
        'status': 'conjectural'
    }
]
try:
    topic = json.loads(backup) if backup else {}
    topic['thesis_mode_enabled'] = True
    topic['raw_author_theses'] = raw_author_theses
    topic['speculative_track_goal'] = '리투오빠식 원가설 중심 강의 생성'
    topic['thesis_core_questions'] = [
        '엔트로피 프레임이 생명활동과 ECM에 어떤 방식으로 연결될 수 있는가?',
        '세포-ECM 접촉면을 노화와 재생의 시스템적 축으로 읽을 수 있는가?',
        'micronized hADM의 설계 가설은 어떤 수준까지 보수적으로 표현 가능한가?'
    ]
    topic['prohibited_literalizations'] = [
        '입증되었다','확실하다','임상적으로 효과가 있다','항노화가 된다','회춘시킨다','sheet형보다 우월하다','인체에서 증명되었다'
    ]
    topic_path.write_text(json.dumps(topic, ensure_ascii=False, indent=2), encoding='utf-8')

    subprocess.run([sys.executable, str(ROOT / 'thesis_foundry' / '07_drafting' / 'hypothesis_salvage_engine.py')], check=True)
    subprocess.run([sys.executable, str(ROOT / 'thesis_foundry' / '07_drafting' / 'speculative_thesis_planner.py')], check=True)

    out = {
        'topic_spec': str(topic_path),
        'speculative_lecture': str(ROOT / 'thesis_foundry' / '07_drafting' / 'claim_controlled_speculative_thesis_lecture_v1.md'),
        'speculative_claim_map': str(ROOT / 'thesis_foundry' / '07_drafting' / 'speculative_claim_map.json'),
        'speculative_release_policy': str(ROOT / 'thesis_foundry' / '07_drafting' / 'speculative_release_policy.json')
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
finally:
    if backup is not None:
        topic_path.write_text(backup, encoding='utf-8')
