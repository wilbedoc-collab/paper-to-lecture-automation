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

    artifacts = [
        {
            'artifact_id': 'review_summary',
            'artifact_type': 'markdown',
            'path': 'outputs/review_summary.md',
            'required_for_downstream': False,
            'incomplete': False,
            'downstream_injection_key': None
        }
    ]
    (output_dir / 'review_summary.md').write_text('# broad review summary\n', encoding='utf-8')
    (log_dir / 'stdout.log').write_text('broad review wrapper executed\n', encoding='utf-8')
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
    produced_paths = [str(output_dir / 'review_summary.md')]
    return {
        'ok': True,
        'engine_name': 'broad_review_builder_wrapper',
        'job_id': run_input['job_id'],
        'subjob_id': run_input['subjob_id'],
        'status': 'succeeded',
        'summary': 'broad review completed',
        'produced_artifacts': produced_paths,
        'artifacts': [
            {
                'artifact_id': 'review_summary',
                'artifact_type': 'review_summary',
                'path': str(output_dir / 'review_summary.md'),
                'producer_engine': 'broad_review_builder_wrapper',
                'producer_subjob_id': run_input.get('subjob_id'),
                'created_at': 'now',
                'handoff_role': 'review_output',
                'consumable_by': [],
                'required_for_downstream': False,
                'metadata': {}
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
