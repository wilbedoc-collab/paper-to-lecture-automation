#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '04_outputs' / 'mixed_mode_plans' / 'mixed_job_plan.json'


def main():
    plan = {
        'input_type': 'mixed',
        'workflow_type': 'sequential',
        'subjobs': [
            {
                'job_id': 'subjob_01',
                'mode': 'exploration_mode',
                'target_engine': 'exploration_mapper',
                'depends_on': [],
                'goal': 'scan trend and map topic contours',
                'produces_artifacts': [
                    '04_outputs/mixed_mode_plans/01_exploration_topic_map.md',
                    '04_outputs/mixed_mode_plans/02_candidate_seed_claims.json'
                ]
            },
            {
                'job_id': 'subjob_02',
                'mode': 'candidate_thesis_mode',
                'target_engine': 'candidate_thesis_adapter',
                'depends_on': ['subjob_01'],
                'goal': 'extract and rank thesis candidates',
                'expected_upstream_artifacts': [
                    '04_outputs/mixed_mode_plans/02_candidate_seed_claims.json'
                ],
                'input_payload_mapping': {
                    'candidate_claims_input': '04_outputs/mixed_mode_plans/02_candidate_seed_claims.json',
                    'topic_context_input': '04_outputs/mixed_mode_plans/01_exploration_topic_map.md'
                },
                'handoff_contract': {
                    'from_subjob': 'subjob_01',
                    'to_subjob': 'subjob_02',
                    'required': True,
                    'missing_payload_behavior': 'failed_controlled'
                }
            }
        ]
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(plan, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
