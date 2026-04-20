#!/usr/bin/env python3
import json
import subprocess
import time
from pathlib import Path

ROOT = Path('/Users/ahnbot/.openclaw/workspace/thesis_foundry').resolve()
RUNNER_ROOT = Path('/Users/ahnbot/.openclaw/workspace/macminibot_runner_mvp').resolve()
SPEC_PATH = ROOT / '06_claim_control' / 'multi_topic_benchmark_spec.json'
OUT_ROOT = ROOT / 'tmp' / 'autonomous_evidence_benchmark'

from autonomous_evidence_bank import run_harvest, atomic_write_json, atomic_write_text, append_event


def build_topic_files(run_dir: Path, topic: dict):
    topic_yaml = run_dir / 'topic_spec.yaml'
    atomic_write_text(topic_yaml, '\n'.join([
        f'topic_id: "{topic["topic_id"]}"',
        f'topic_class: "{topic["topic_class"]}"',
        f'domain_group: "{topic["domain_group"]}"',
        f'topic: "{topic["topic_text"]}"',
        'mode: "claim_control_builder"',
        f'main_thesis: "{topic["topic_text"]}"',
    ]) + '\n')
    descriptor = run_dir / 'lecture_automation_canonical_path.json'
    atomic_write_json(descriptor, {
        'contract_name': 'lecture_claim_control_descriptor_v1',
        'topic_id': topic['topic_id'],
        'topic_class': topic['topic_class'],
        'domain_group': topic['domain_group'],
        'input_topic': str(topic_yaml.resolve()),
        'claim_decomposition': str((run_dir / 'claim_map.json').resolve()),
        'retrieval_summary': str((run_dir / 'claim_retrieval_summary.json').resolve()),
        'evidence_grading': str((run_dir / 'evidence_grading.json').resolve()),
        'lecture_draft': str((run_dir / 'claim_controlled_lecture_v1.md').resolve()),
        'short_briefing': str((run_dir / 'claim_controlled_briefing_v1.md').resolve()),
        'validation_target': str((run_dir / 'lecture_automation_validation.json').resolve()),
        'entrypoint': str((ROOT / 'claim_control_layer.py').resolve()),
        'topic_thesis_line': topic['topic_text'],
        'evidence_bank_records': str((run_dir / 'evidence_bank_records.json').resolve())
    })
    return topic_yaml, descriptor


def run_direct(topic: dict, run_dir: Path):
    harvest = run_harvest(topic, run_dir)
    topic_yaml, descriptor = build_topic_files(run_dir, topic)
    proc = subprocess.run(['python3', str(ROOT / 'claim_control_layer.py'), str(topic_yaml), str(descriptor)], cwd=str(run_dir), capture_output=True, text=True, timeout=120)
    atomic_write_text(run_dir / 'direct_stdout.log', proc.stdout)
    atomic_write_text(run_dir / 'direct_stderr.log', proc.stderr)
    payload = json.loads(proc.stdout) if proc.stdout.strip() else {'status': 'BLOCKED', 'issues': ['EMPTY_STDOUT']}
    validation = json.loads((run_dir / 'lecture_automation_validation.json').read_text(encoding='utf-8')) if (run_dir / 'lecture_automation_validation.json').exists() else None
    return {'mode': 'direct', 'harvest': harvest, 'payload': payload, 'validation': validation, 'run_root': str(run_dir.resolve()), 'exit_code': proc.returncode}


def run_runner(topic: dict, run_dir: Path):
    harvest = run_harvest(topic, run_dir)
    topic_yaml, descriptor = build_topic_files(run_dir, topic)
    job_spec = run_dir / 'job_spec.json'
    atomic_write_json(job_spec, {
        'job_id': f"{topic['topic_id']}_autonomous_runner_job",
        'goal': f"Autonomous evidence lecture path for {topic['topic_id']}",
        'status': 'pending',
        'current_checkpoint': 'current_state_inventory',
        'retry_count': 0,
        'resume_count': 0,
        'recovery_count': 0,
        'checkpoints': ['current_state_inventory','runner_implementation','isolated_run_execution','resume_retry_validation','final_completion'],
        'command': f'python3 {ROOT / "claim_control_layer.py"}',
        'canonical_descriptor': str(descriptor.resolve()),
        'canonical_topic_spec': str(topic_yaml.resolve())
    })
    proc = subprocess.run(['python3', str(RUNNER_ROOT / 'run_single_job.py'), str(job_spec)], cwd=str(RUNNER_ROOT), capture_output=True, text=True, timeout=180)
    atomic_write_text(run_dir / 'runner_stdout.log', proc.stdout)
    atomic_write_text(run_dir / 'runner_stderr.log', proc.stderr)
    payload = json.loads(proc.stdout) if proc.stdout.strip() else {'status': 'BLOCKED', 'reason': 'EMPTY_STDOUT'}
    return {'mode': 'runner', 'harvest': harvest, 'payload': payload, 'run_root': payload.get('run_dir'), 'exit_code': proc.returncode}


def collect_validation(result):
    if result['mode'] == 'direct':
        return result.get('validation') or {}
    run_root = Path(result['run_root'])
    artifacts_path = run_root / 'artifacts' / 'produced_artifacts.json'
    if not artifacts_path.exists():
        return {}
    artifacts = json.loads(artifacts_path.read_text(encoding='utf-8'))
    for p in artifacts.get('artifacts', []):
        if p.endswith('lecture_automation_validation.json'):
            vp = Path(p)
            if vp.exists():
                return json.loads(vp.read_text(encoding='utf-8'))
    return {}


def main():
    spec = json.loads(SPEC_PATH.read_text(encoding='utf-8'))
    bench_root = OUT_ROOT / time.strftime('%Y%m%d_%H%M%S')
    bench_root.mkdir(parents=True, exist_ok=True)
    events_path = bench_root / 'benchmark_events.jsonl'
    results = []
    for idx, topic in enumerate(spec['topics']):
        run_dir = bench_root / topic['topic_id']
        run_dir.mkdir(parents=True, exist_ok=True)
        append_event(events_path, {'event': 'topic_start', 'topic_id': topic['topic_id']})
        result = run_direct(topic, run_dir) if idx == 0 else run_runner(topic, run_dir)
        validation = collect_validation(result)
        status = validation.get('status') or result.get('payload', {}).get('status', 'BLOCKED')
        results.append({
            'topic_id': topic['topic_id'],
            'topic_class': topic['topic_class'],
            'status': status,
            'mode': result['mode'],
            'run_root': result['run_root'],
            'harvest': result['harvest'],
            'validation': validation,
            'result': result
        })
        append_event(events_path, {'event': 'topic_done', 'topic_id': topic['topic_id'], 'status': status})
    atomic_write_json(bench_root / 'benchmark_results.json', results)
    print(json.dumps({'benchmark_root': str(bench_root), 'results': results}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
