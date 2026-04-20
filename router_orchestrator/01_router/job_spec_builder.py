#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / '03_jobs' / 'sample_job_specs' / 'sample_input.json'
ROUTER = ROOT / '04_outputs' / 'router_decisions' / 'router_decision.json'
SOURCE = ROOT / '04_outputs' / 'normalized_job_specs' / 'source_policy.json'
OUTDIR = ROOT / '04_outputs' / 'normalized_job_specs'


def main():
    payload = json.loads(SAMPLE.read_text(encoding='utf-8')) if SAMPLE.exists() else {}
    router = json.loads(ROUTER.read_text(encoding='utf-8')) if ROUTER.exists() else {}
    source = json.loads(SOURCE.read_text(encoding='utf-8')) if SOURCE.exists() else {}
    spec = {
        'input_text': payload.get('input_text', ''),
        'detected_mode': router.get('detected_mode', ''),
        'source_policy': source.get('source_policy', 'pubmed_only'),
        'target_engine': router.get('recommended_engine', ''),
        'audience': payload.get('audience', 'default'),
        'objective': payload.get('objective', ''),
        'desired_output_types': payload.get('desired_output_types', []),
        'citation_density_policy': payload.get('citation_density_policy', 'normal'),
        'exploration_depth': payload.get('exploration_depth', 'standard'),
        'thesis_depth': payload.get('thesis_depth', 'standard'),
        'candidate_thesis_generation_required': payload.get('candidate_thesis_generation_required', False),
        'downstream_thesis_handoff_allowed': payload.get('downstream_thesis_handoff_allowed', False),
        'ambiguity_flag': False,
        'mode_confidence': router.get('confidence', 0)
    }
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / 'job_spec_normalized.json').write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding='utf-8')
    yaml_lines = [f"{k}: {json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict, bool)) else v}" for k, v in spec.items()]
    (OUTDIR / 'job_spec.yaml').write_text('\n'.join(yaml_lines), encoding='utf-8')
    print(json.dumps(spec, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
