#!/usr/bin/env python3
import json
from pathlib import Path


def run_engine(run_input: dict) -> dict:
    output_dir = Path(run_input['output_dir'])
    log_dir = Path(run_input['log_dir'])
    manifest_path = Path(run_input['artifact_manifest_path'])
    output_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    scenario = run_input.get('runtime_context', {}).get('test_scenario')

    artifacts = [
        {
            'artifact_id': 'exploration_summary',
            'artifact_type': 'markdown',
            'path': 'outputs/exploration_summary.md',
            'required_for_downstream': True,
            'incomplete': False,
            'downstream_injection_key': 'topic_context_input'
        },
        {
            'artifact_id': 'candidate_seed_claims',
            'artifact_type': 'json',
            'path': 'outputs/candidate_seed_claims.json',
            'required_for_downstream': True,
            'incomplete': False,
            'downstream_injection_key': 'candidate_claim_input',
            'json_pointer': '/claims',
            'selection_policy': 'top_1',
            'value_type': 'str'
        }
    ]
    if scenario == 'missing_candidate_artifact':
        artifacts = [a for a in artifacts if a['artifact_id'] != 'candidate_seed_claims']
        (output_dir / 'exploration_summary.md').write_text('# exploration summary\n', encoding='utf-8')
    else:
        (output_dir / 'exploration_summary.md').write_text('# exploration summary\n', encoding='utf-8')
        claims_payload = {"claims": ["ECM remodeling may matter for longevity interpretation"]}
        if scenario == 'payload_empty':
            claims_payload = {"claims": []}
        (output_dir / 'candidate_seed_claims.json').write_text(json.dumps(claims_payload, ensure_ascii=False) + '\n', encoding='utf-8')
        if scenario == 'incomplete_required':
            for a in artifacts:
                if a['artifact_id'] == 'candidate_seed_claims':
                    a['incomplete'] = True
    (log_dir / 'stdout.log').write_text('exploration wrapper executed\n', encoding='utf-8')
    manifest = {
        'request_id': run_input['request_id'],
        'job_id': run_input['job_id'],
        'subjob_id': run_input['subjob_id'],
        'run_id': Path(run_input['run_dir']).name,
        'engine_name': run_input['engine_name'],
        'created_at': 'now',
        'status': 'succeeded',
        'artifacts': artifacts
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    produced_paths = [str(output_dir / 'exploration_summary.md'), str(output_dir / 'candidate_seed_claims.json')]
    return {
        'ok': True,
        'engine_name': 'exploration_mapper_wrapper',
        'job_id': run_input['job_id'],
        'subjob_id': run_input['subjob_id'],
        'status': 'succeeded',
        'summary': 'Exploration summary generated successfully.',
        'produced_artifacts': produced_paths,
        'artifacts': [
            {
                'artifact_id': 'exploration_summary',
                'artifact_type': 'exploration_summary',
                'path': str(output_dir / 'exploration_summary.md'),
                'producer_engine': 'exploration_mapper_wrapper',
                'producer_subjob_id': run_input.get('subjob_id'),
                'created_at': 'now',
                'handoff_role': 'exploration_output',
                'consumable_by': ['candidate_thesis_adapter'],
                'required_for_downstream': True,
                'metadata': {'downstream_injection_key': 'topic_context_input'}
            },
            {
                'artifact_id': 'candidate_seed_claims',
                'artifact_type': 'candidate_seed_claims',
                'path': str(output_dir / 'candidate_seed_claims.json'),
                'producer_engine': 'exploration_mapper_wrapper',
                'producer_subjob_id': run_input.get('subjob_id'),
                'created_at': 'now',
                'handoff_role': 'candidate_pool',
                'consumable_by': ['candidate_thesis_adapter'],
                'required_for_downstream': True,
                'metadata': {'downstream_injection_key': 'candidate_claim_input', 'json_pointer': '/claims', 'selection_policy': 'top_1', 'value_type': 'str'}
            }
        ],
        'artifact_manifest_path': str(manifest_path),
        'handoff_candidates': [],
        'metrics': {},
        'stdout_log_path': str(log_dir / 'stdout.log'),
        'stderr_log_path': None,
        'logs': {
            'stdout_log': str(log_dir / 'stdout.log'),
            'stderr_log': None,
            'engine_trace_log': None
        },
        'error_code': None,
        'error_message': None,
        'error': {
            'code': None,
            'message': None
        }
    }
