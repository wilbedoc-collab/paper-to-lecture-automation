import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / 'thesis_foundry' / '07_drafting' / 'four_topic_runs'
OUT_DIR.mkdir(parents=True, exist_ok=True)

topics = [
    {
        'slug': 'topic_01_decellularized_ecm_entropy',
        'title': 'decellulized ECM은 인체에 적용가능한 가장 엔트로피가 낮은 물질이다',
        'raw_author_theses': [
            {'text': 'decellulized ECM은 인체에 적용가능한 가장 엔트로피가 낮은 물질이다', 'type': 'philosophical_bridge_line', 'status': 'conjectural'}
        ]
    },
    {
        'slug': 'topic_02_life_entropy_resistance',
        'title': '생명활동은 엔트로피 증가에 저항하는 활동이다',
        'raw_author_theses': [
            {'text': '생명활동은 엔트로피 증가에 저항하는 활동이다', 'type': 'philosophical_bridge_line', 'status': 'conceptual'}
        ]
    },
    {
        'slug': 'topic_03_aging_contact_surface',
        'title': '노화는 세포와 ecm사이의 접촉면 감소로 나타나고 특히 ecm과 접촉면을 증가시키는 경우는 항노화로 나타난다',
        'raw_author_theses': [
            {'text': '노화는 세포와 ecm사이의 접촉면 감소로 나타나고 특히 ecm과 접촉면을 증가시키는 경우는 항노화로 나타난다', 'type': 'systems_interpretation_line', 'status': 'plausible'}
        ]
    },
    {
        'slug': 'topic_04_micronized_hadm_amplification',
        'title': 'micronized hADM은 sheet형 hADM에서 나타나는 모든 재생기전을 접촉면을 폭발적으로 증가시키는 방법으로 극대화한다',
        'raw_author_theses': [
            {'text': 'micronized hADM은 sheet형 hADM에서 나타나는 모든 재생기전을 접촉면을 폭발적으로 증가시키는 방법으로 극대화한다', 'type': 'product_extrapolation_line', 'status': 'conjectural'}
        ]
    },
]

topic_path = ROOT / 'thesis_foundry' / '01_intake' / 'topic_spec.json'
backup = topic_path.read_text(encoding='utf-8') if topic_path.exists() else None
results = []
try:
    base_topic = json.loads(backup) if backup else {}
    for topic in topics:
        topic_obj = dict(base_topic)
        topic_obj['source_input'] = topic['title']
        topic_obj['topic_thesis_line'] = topic['title']
        topic_obj['thesis_mode_enabled'] = True
        topic_obj['raw_author_theses'] = topic['raw_author_theses']
        topic_obj['speculative_track_goal'] = f"{topic['title']}에 대한 독립 강의 생성"
        topic_obj['prohibited_literalizations'] = ['입증되었다','확실하다','임상적으로 효과가 있다','항노화가 된다','회춘시킨다','sheet형보다 우월하다','인체에서 증명되었다']
        topic_path.write_text(json.dumps(topic_obj, ensure_ascii=False, indent=2), encoding='utf-8')

        steps = [
            ROOT / 'thesis_foundry' / '07_drafting' / 'hypothesis_salvage_engine.py',
            ROOT / 'thesis_foundry' / '07_drafting' / 'speculative_thesis_planner.py',
            ROOT / 'thesis_foundry' / '07_drafting' / 'speculative_lecture_renderer.py',
            ROOT / 'thesis_foundry' / '07_drafting' / 'speculative_llm_polish_validator.py',
            ROOT / 'thesis_foundry' / '07_drafting' / 'decompose_thesis_first_lecture.py',
            ROOT / 'thesis_foundry' / 'build_reverse_audit_queries.py',
            ROOT / 'thesis_foundry' / 'build_sentence_alignment_verdicts.py',
            ROOT / 'thesis_foundry' / 'build_dual_lane_convergence.py',
        ]
        for step in steps:
            subprocess.run([sys.executable, str(step)], check=True)

        src = ROOT / 'thesis_foundry' / '07_drafting' / 'converged_master_lecture_v1.md'
        dst = OUT_DIR / f"{topic['slug']}_converged_master_lecture_v1.md"
        dst.write_text(src.read_text(encoding='utf-8'), encoding='utf-8')
        results.append({'slug': topic['slug'], 'title': topic['title'], 'output': str(dst)})

    print(json.dumps({'status': 'PASS', 'results': results}, ensure_ascii=False, indent=2))
finally:
    if backup is not None:
        topic_path.write_text(backup, encoding='utf-8')
