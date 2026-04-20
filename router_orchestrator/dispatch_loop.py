#!/usr/bin/env python3
import json
from pathlib import Path
from execution_controller import load_state, save_state, register_subjob, start_subjob, complete_subjob, fail_subjob
from exploration_mapper_wrapper import run_engine as run_exploration
from thesis_foundry_wrapper import run_engine as run_thesis
from broad_review_builder_wrapper import run_engine as run_review
from wrapper_result_validator import validate_wrapper_result
from handoff_resolver import resolve_handoff

ROOT = Path(__file__).resolve().parent
JOB_ROOT = ROOT / 'jobs' / 'demo_job'

WRAPPERS = {
    'exploration_mapper': run_exploration,
    'deep_thesis_builder': run_thesis,
    'broad_review_builder': run_review,
}


def next_run_dir(subjob_id: str) -> Path:
    runs_root = JOB_ROOT / 'subjobs' / subjob_id / 'runs'
    runs_root.mkdir(parents=True, exist_ok=True)
    existing = sorted(p.name for p in runs_root.glob('run_*') if p.is_dir())
    next_idx = len(existing) + 1
    run_dir = runs_root / f'run_{next_idx:02d}'
    (run_dir / 'outputs').mkdir(parents=True, exist_ok=True)
    (run_dir / 'logs').mkdir(parents=True, exist_ok=True)
    (run_dir / 'artifacts').mkdir(parents=True, exist_ok=True)
    latest = JOB_ROOT / 'subjobs' / subjob_id / 'latest'
    if latest.exists() or latest.is_symlink():
        latest.unlink()
    latest.symlink_to(run_dir, target_is_directory=True)
    return run_dir


def artifact_manifest_path():
    p = JOB_ROOT / 'artifacts' / 'manifest.json'
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def append_artifacts(records):
    path = artifact_manifest_path()
    if path.exists():
        existing = json.loads(path.read_text(encoding='utf-8'))
    else:
        existing = []
    existing.extend(records)
    path.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding='utf-8')


def build_run_input(subjob_id, engine_name, mode, input_text, payload_inputs=None, runtime_context=None):
    run_dir = next_run_dir(subjob_id)
    return {
        'request_id': '2026-04-06-001',
        'job_id': 'demo_job',
        'subjob_id': subjob_id,
        'engine_name': engine_name + '_wrapper',
        'workflow_type': 'sequential',
        'mode': mode,
        'goal': 'orchestrated wrapper execution',
        'input_text': input_text,
        'normalized_topic': input_text,
        'source_policy': 'pubmed_only',
        'input_payload': {},
        'payload_inputs': payload_inputs or {},
        'expected_outputs': [],
        'upstream_artifacts': [],
        'run_dir': str(run_dir),
        'output_dir': str(run_dir / 'outputs'),
        'log_dir': str(run_dir / 'logs'),
        'artifact_manifest_path': str(run_dir / 'artifacts' / 'manifest.json'),
        'runtime_context': runtime_context or {},
        'timeout_sec': 300,
        'execution_constraints': {
            'timeout_seconds': 300,
            'retry_budget_remaining': 1,
            'allow_fallback': True
        }
    }


def run_single(subjob_id, engine_name, mode, input_text, payload_inputs=None, runtime_context=None):
    reg = register_subjob(subjob_id, pending=True)
    if reg['status'] != 'ok':
        return reg
    start = start_subjob(subjob_id)
    if start.get('status') == 'blocked':
        return start
    result = WRAPPERS[engine_name](build_run_input(subjob_id, engine_name, mode, input_text, payload_inputs, runtime_context))
    validation = validate_wrapper_result(result)
    if result.get('ok') and validation.get('ok'):
        append_artifacts(result['artifacts'])
        complete_subjob(subjob_id, outputs=[a['path'] for a in result['artifacts']])
        return {'result': result, 'validation': validation}
    fail_subjob(subjob_id, terminal=False)
    return {'result': result, 'validation': validation}


def mark_blocked(subjob_id, reason):
    state = load_state()
    if subjob_id not in state['subjob_states']:
        register_subjob(subjob_id, pending=False)
        state = load_state()
    state['subjob_states'][subjob_id] = 'blocked'
    if subjob_id not in state['failed_subjobs']:
        state['failed_subjobs'].append(subjob_id)
    state['workflow_status'] = 'blocked_missing_dependency'
    state['termination_reason'] = reason
    state['termination'] = {'final_status': 'blocked_missing_dependency', 'reason': reason}
    save_state(state)


def finalize_success():
    state = load_state()
    state['workflow_status'] = 'success'
    state['termination_reason'] = None
    state['termination'] = {'final_status': 'success', 'reason': None}
    save_state(state)


def finalize_failure(reason):
    state = load_state()
    if state.get('workflow_status') == 'blocked_missing_dependency':
        return
    state['workflow_status'] = 'failed_controlled'
    state['termination_reason'] = reason
    state['termination'] = {'final_status': 'failed_controlled', 'reason': reason}
    save_state(state)


def run_mixed(state):
    input_text = state.get('input_text', '')
    runtime_context = state.get('runtime_context', {})
    exploration = run_single('exploration_01', 'exploration_mapper', 'exploration_mode', input_text, runtime_context=runtime_context)
    if not exploration.get('result', {}).get('ok') or not exploration.get('validation', {}).get('ok'):
        mark_blocked('thesis_01', 'EXPLORATION_VALIDATION_FAILED')
        return exploration

    manifest_path = exploration['result']['artifact_manifest_path']
    try:
        payload = resolve_handoff(manifest_path)['payload']
    except Exception as e:
        mark_blocked('thesis_01', str(e))
        return {'status': 'blocked', 'reason': str(e), 'source': 'handoff_resolver'}

    claim = payload.get('candidate_claim_input')
    if not isinstance(claim, str) or not claim.strip():
        mark_blocked('thesis_01', 'PAYLOAD_EMPTY')
        return {'status': 'blocked', 'reason': 'PAYLOAD_EMPTY', 'source': 'payload_validation'}

    thesis = run_single('thesis_01', 'deep_thesis_builder', 'thesis_mode', input_text, payload_inputs=payload)
    if not thesis.get('result', {}).get('ok') or not thesis.get('validation', {}).get('ok'):
        finalize_failure('THESIS_VALIDATION_FAILED')
        return {'exploration': exploration, 'thesis': thesis}

    finalize_success()
    return {'exploration': exploration, 'thesis': thesis}


def main():
    state = load_state()
    input_text = state.get('input_text', '')
    mode = state.get('detected_mode', 'exploration_mode')

    if mode == 'mixed_mode':
        result = run_mixed(state)
    elif mode == 'exploration_mode':
        result = run_single('subjob_01', 'exploration_mapper', mode, input_text)
        if result.get('result', {}).get('ok') and result.get('validation', {}).get('ok'):
            finalize_success()
        else:
            finalize_failure('EXPLORATION_VALIDATION_FAILED')
    elif mode == 'thesis_mode':
        result = run_single('subjob_01', 'deep_thesis_builder', mode, input_text)
        if result.get('result', {}).get('ok') and result.get('validation', {}).get('ok'):
            finalize_success()
        else:
            finalize_failure('THESIS_VALIDATION_FAILED')
    else:
        result = run_single('subjob_01', 'broad_review_builder', mode, input_text)
        if result.get('result', {}).get('ok') and result.get('validation', {}).get('ok'):
            finalize_success()
        else:
            finalize_failure('REVIEW_VALIDATION_FAILED')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
