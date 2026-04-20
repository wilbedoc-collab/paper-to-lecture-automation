#!/usr/bin/env python3
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE = ROOT / '04_outputs' / 'active_jobs' / 'job_state.json'

SCENARIOS = [
    ('missing_candidate_artifact', 'required artifact missing'),
    ('incomplete_required', 'required artifact incomplete=true'),
    ('payload_empty', 'claims=[] payload empty'),
]

BASE = {
    'schema_version': '1.1',
    'request_id': '2026-04-06-failure',
    'input_text': 'ECM과 항노화의 미래라는 강의 주제로 먼저 논지 후보를 탐색하고 그중 하나를 thesis로 발전시켜줘',
    'normalized_topic': 'ECM과 항노화의 미래',
    'detected_mode': 'mixed_mode',
    'mode_confidence': 0.95,
    'matched_rules': ['mixed_intent_detected'],
    'source_policy': 'pubmed_only',
    'target_workflow_type': 'sequential',
    'parent_request_id': None,
    'workflow_status': 'pending',
    'resume_supported': True,
    'created_at': '2026-04-06T17:58:00+09:00',
    'updated_at': '2026-04-06T17:58:00+09:00',
    'current_subjob_id': None,
    'completed_subjobs': [],
    'pending_subjobs': [],
    'failed_subjobs': [],
    'skipped_subjobs': [],
    'subjob_states': {},
    'subjobs': [],
    'dependency_graph': {},
    'input_payload_mapping': {},
    'produced_artifacts': [],
    'retry_count_total': 0,
    'fallback_count_total': 0,
    'escalation_count_total': 0,
    'engine_path': [],
    'engine_hop_count': 0,
    'active_lock_owner': None,
    'next_dispatch_candidate': None,
    'termination_reason': None,
    'last_checkpoint_at': None,
    'counters': {
        'total_subjobs_spawned': 0,
        'orchestration_depth': 0,
        'total_engine_hops': 0,
        'total_retries_across_workflow': 0,
        'total_fallback_events': 0,
        'total_escalations': 0
    },
    'active_lock': None,
    'artifacts': None,
    'termination': None,
    'audit': None,
    'orchestration_depth': 0,
    'total_subjobs_spawned': 0,
    'max_total_subjobs_per_request': 5,
    'max_orchestration_depth': 4,
    'max_total_engine_hops': 6,
    'max_total_retries_across_workflow': 4,
    'max_fallback_events_per_request': 2
}

results = []
for idx, (scenario, note) in enumerate(SCENARIOS, start=1):
    state = dict(BASE)
    state['request_id'] = f'2026-04-06-failure-{idx:02d}'
    state['runtime_context'] = {'test_scenario': scenario}
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding='utf-8')
    subprocess.run(['find', str(ROOT / '04_outputs' / 'active_jobs'), '-name', '.lock_*', '-delete'], check=False)
    run = subprocess.run(['python3', 'dispatch_loop.py'], cwd=str(ROOT), capture_output=True, text=True)
    final_state = json.loads(STATE.read_text(encoding='utf-8'))
    results.append({
        'scenario': scenario,
        'note': note,
        'returncode': run.returncode,
        'stdout': run.stdout,
        'stderr': run.stderr,
        'workflow_status': final_state.get('workflow_status'),
        'termination': final_state.get('termination'),
        'subjob_states': final_state.get('subjob_states')
    })

out = ROOT / '04_outputs' / 'failure_path_results_2026-04-06.json'
out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(results, ensure_ascii=False, indent=2))
