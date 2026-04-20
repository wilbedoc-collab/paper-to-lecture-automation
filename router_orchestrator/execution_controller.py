#!/usr/bin/env python3
import json
from datetime import datetime
from pathlib import Path
from state_contracts import validate_job_state_dict, load_job_state, dump_job_state_atomic

ROOT = Path(__file__).resolve().parent
ACTIVE = ROOT / '04_outputs' / 'active_jobs'
JOB_STATE = ACTIVE / 'job_state.json'
CHECKPOINT = ACTIVE / 'checkpoint_history.jsonl'
POLICY = ROOT / '00_specs' / 'execution_policy.yaml'

MAX_TOTAL_SUBJOBS = 5
MAX_ORCH_DEPTH = 4
MAX_ENGINE_HOPS = 6
MAX_RETRIES = 4
MAX_FALLBACKS = 2


def load_state():
    return load_job_state(JOB_STATE)


def save_state(state):
    now = datetime.now().isoformat(timespec='seconds')
    state['last_checkpoint_at'] = now
    state['updated_at'] = now
    if not state.get('created_at'):
        state['created_at'] = now
    dump_job_state_atomic(state, JOB_STATE)
    with CHECKPOINT.open('a', encoding='utf-8') as f:
        f.write(json.dumps({
            'event': 'checkpoint',
            'request_id': state.get('request_id'),
            'workflow_status': state.get('workflow_status'),
            'current_subjob_id': state.get('current_subjob_id'),
            'time': state.get('last_checkpoint_at')
        }, ensure_ascii=False) + '\n')


def register_subjob(job_id, pending=True, depends_on=None, payload_mapping=None):
    state = load_state()
    if state['total_subjobs_spawned'] >= MAX_TOTAL_SUBJOBS:
        state['workflow_status'] = 'partial_success'
        state['termination_reason'] = 'max_total_subjobs_exceeded'
        save_state(state)
        return {'status': 'blocked', 'reason': 'max_total_subjobs_exceeded'}
    state['total_subjobs_spawned'] += 1
    if pending:
        state['pending_subjobs'].append(job_id)
    state['dependency_graph'][job_id] = depends_on or []
    state['input_payload_mapping'][job_id] = payload_mapping or {}
    state['subjob_states'][job_id] = 'pending'
    state['subjobs'].append({
        'job_id': job_id,
        'mode': state.get('detected_mode', 'unknown_mode'),
        'target_engine': '',
        'status': 'pending',
        'depends_on': depends_on or [],
        'goal': '',
        'handoff_contract': {
            'required': False,
            'missing_payload_behavior': 'failed_controlled'
        }
    })
    state['counters']['total_subjobs_spawned'] = len(state['subjobs'])
    state['next_dispatch_candidate'] = state['pending_subjobs'][0] if state['pending_subjobs'] else None
    save_state(state)
    return {'status': 'ok', 'job_id': job_id}


def start_subjob(job_id):
    lock_file = ACTIVE / f'.lock_{job_id}'
    if lock_file.exists():
        state = load_state()
        state['workflow_status'] = 'failed_controlled'
        state['termination_reason'] = 'CONCURRENT_EXECUTION_DETECTED'
        save_state(state)
        return {'status': 'blocked', 'reason': 'CONCURRENT_EXECUTION_DETECTED'}
    lock_file.write_text(json.dumps({'job_id': job_id, 'started_at': datetime.now().isoformat(timespec='seconds')}), encoding='utf-8')

    state = load_state()
    state['workflow_status'] = 'running'
    state['current_subjob_id'] = job_id
    state['active_lock_owner'] = job_id
    if job_id in state['pending_subjobs']:
        state['pending_subjobs'].remove(job_id)
    state['subjob_states'][job_id] = 'running'
    state['next_dispatch_candidate'] = state['pending_subjobs'][0] if state['pending_subjobs'] else None
    save_state(state)
    sub = {
        'job_id': job_id,
        'status': 'running',
        'started_at': datetime.now().isoformat(timespec='seconds'),
        'ended_at': None,
        'retry_count': 0,
        'fallback_used': False,
        'escalation_used': False,
        'input_payload_mapping': state['input_payload_mapping'].get(job_id, {}),
        'output_artifacts': []
    }
    (ACTIVE / f'subjob_state_{job_id}.json').write_text(json.dumps(sub, ensure_ascii=False, indent=2), encoding='utf-8')
    return {'status': 'ok', 'job_id': job_id}


def complete_subjob(job_id, outputs=None):
    state = load_state()
    state['completed_subjobs'].append(job_id)
    state['current_subjob_id'] = None
    state['active_lock_owner'] = None
    state['subjob_states'][job_id] = 'succeeded'
    state['produced_artifacts'].extend(outputs or [])
    save_state(state)
    subfile = ACTIVE / f'subjob_state_{job_id}.json'
    sub = json.loads(subfile.read_text(encoding='utf-8'))
    sub['status'] = 'succeeded'
    sub['ended_at'] = datetime.now().isoformat(timespec='seconds')
    sub['output_artifacts'] = outputs or []
    subfile.write_text(json.dumps(sub, ensure_ascii=False, indent=2), encoding='utf-8')
    lock_file = ACTIVE / f'.lock_{job_id}'
    if lock_file.exists():
        lock_file.unlink()


def fail_subjob(job_id, terminal=False):
    state = load_state()
    state['failed_subjobs'].append(job_id)
    state['current_subjob_id'] = None
    state['active_lock_owner'] = None
    state['subjob_states'][job_id] = 'failed_terminal' if terminal else 'failed_retryable'
    save_state(state)
    subfile = ACTIVE / f'subjob_state_{job_id}.json'
    sub = json.loads(subfile.read_text(encoding='utf-8'))
    sub['status'] = 'failed_terminal' if terminal else 'failed_retryable'
    sub['ended_at'] = datetime.now().isoformat(timespec='seconds')
    subfile.write_text(json.dumps(sub, ensure_ascii=False, indent=2), encoding='utf-8')
    lock_file = ACTIVE / f'.lock_{job_id}'
    if lock_file.exists():
        lock_file.unlink()


def main():
    state = load_state()
    print(json.dumps(state, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
