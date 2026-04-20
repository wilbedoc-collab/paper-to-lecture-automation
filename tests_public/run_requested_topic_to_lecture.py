import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPIC_TEXT = '노화는 세포와 ecm의 접촉면의 감소로 나타나며 접촉면의 증가는 노화의 회복으로 나타난다'

sys.path.insert(0, str(ROOT / 'router_orchestrator' / '02_shared'))
import topic_spec_builder as tsb

intake_dir = ROOT / 'thesis_foundry' / '01_intake'
intake_dir.mkdir(parents=True, exist_ok=True)
pre, classified, spec = tsb.build_topic_spec(TOPIC_TEXT)
pre['artifact_target'] = str(intake_dir / 'topic_preprocess.json')
(intake_dir / 'topic_preprocess.json').write_text(json.dumps(pre, ensure_ascii=False, indent=2), encoding='utf-8')
(intake_dir / 'topic_spec.json').write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding='utf-8')
(intake_dir / 'topic_spec_normalized.json').write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding='utf-8')
(intake_dir / 'topic_spec.yaml').write_text('\n'.join(tsb.to_yaml(spec)) + '\n', encoding='utf-8')
(intake_dir / 'topic_classification.json').write_text(json.dumps(classified, ensure_ascii=False, indent=2), encoding='utf-8')
(intake_dir / 'topic_spec_validation.json').write_text(json.dumps(tsb.validate_spec(spec), ensure_ascii=False, indent=2), encoding='utf-8')

steps = [
    [sys.executable, str(ROOT / 'thesis_foundry' / 'retrieval_bridge_v4.py')],
    [sys.executable, str(ROOT / 'thesis_foundry' / 'build_parsing_handoff_manifest.py')],
    [sys.executable, str(ROOT / 'thesis_foundry' / 'validate_parsing_handoff.py')],
    [sys.executable, str(ROOT / 'thesis_foundry' / 'build_evidence_cards.py'), str(ROOT / 'thesis_foundry' / '03_harvest' / 'parsing_handoff_manifest.json')],
    [sys.executable, str(ROOT / 'thesis_foundry' / 'validate_evidence_cards_trace.py')],
    [sys.executable, str(ROOT / 'thesis_foundry' / 'validate_evidence_cards_semantic_quality.py')],
    [sys.executable, str(ROOT / 'thesis_foundry' / 'build_claim_control_handoff_manifest.py')],
    [sys.executable, str(ROOT / 'thesis_foundry' / 'grade_evidence_bridge.py')],
    [sys.executable, str(ROOT / 'thesis_foundry' / '07_drafting' / 'guarded_drafting_program.py')],
]
for cmd in steps:
    subprocess.run(cmd, check=True)

result = {
    'topic': TOPIC_TEXT,
    'lecture': str(ROOT / 'thesis_foundry' / '07_drafting' / 'claim_controlled_lecture_v1.md'),
    'briefing': str(ROOT / 'thesis_foundry' / '07_drafting' / 'claim_controlled_briefing_v1.md'),
    'topic_spec': str(intake_dir / 'topic_spec.json')
}
print(json.dumps(result, ensure_ascii=False, indent=2))
