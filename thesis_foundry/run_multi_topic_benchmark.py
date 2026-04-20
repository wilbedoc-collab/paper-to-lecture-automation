#!/usr/bin/env python3
import json
import os
import subprocess
import time
from pathlib import Path

ROOT = Path('/Users/ahnbot/.openclaw/workspace/thesis_foundry').resolve()
RUNNER_ROOT = Path('/Users/ahnbot/.openclaw/workspace/macminibot_runner_mvp').resolve()
STACK_ROOT = Path('/Users/ahnbot/openclaw-stack').resolve()
SPEC_PATH = ROOT / '06_claim_control' / 'multi_topic_benchmark_spec.json'
OUT_ROOT = ROOT / 'tmp' / 'topic_class_aware_benchmark'


def atomic_write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    with tmp.open('w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def atomic_write_text(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    with tmp.open('w', encoding='utf-8') as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def log_event(events_path: Path, event: dict):
    events_path.parent.mkdir(parents=True, exist_ok=True)
    with events_path.open('a', encoding='utf-8') as f:
        f.write(json.dumps(event, ensure_ascii=False) + '\n')


def build_topic_files(run_dir: Path, topic: dict):
    topic_json = run_dir / 'topic_input.json'
    atomic_write_json(topic_json, topic)
    topic_yaml = run_dir / 'topic_spec.yaml'
    atomic_write_text(topic_yaml, '\n'.join([
        f'topic_id: "{topic["topic_id"]}"',
        f'topic_class: "{topic["topic_class"]}"',
        f'domain_group: "{topic["domain_group"]}"',
        f'topic: "{topic["topic_text"]}"',
        'mode: "claim_control_builder"',
        f'main_thesis: "{topic["topic_text"]}"',
        'keywords_support:',
        f'- "{topic["topic_class"]} support"',
        'keywords_counter:',
        f'- "{topic["topic_class"]} limitation"',
    ]) + '\n')
    descriptor = run_dir / 'lecture_automation_canonical_path.json'
    atomic_write_json(descriptor, {
        'contract_name': 'lecture_claim_control_descriptor_v1',
        'topic_id': topic['topic_id'],
        'topic_class': topic['topic_class'],
        'domain_group': topic['domain_group'],
        'input_topic': str(topic_yaml.resolve()),
        'topic_gate': str((ROOT / 'claim_control_layer.py').resolve()) + '::topic_gate',
        'claim_decomposition': str((run_dir / 'claim_map.json').resolve()),
        'retrieval_summary': str((run_dir / 'claim_retrieval_summary.json').resolve()),
        'evidence_grading': str((run_dir / 'evidence_grading.json').resolve()),
        'output_gate': str((ROOT / 'claim_control_layer.py').resolve()) + '::build_output',
        'lecture_draft': str((run_dir / 'claim_controlled_lecture_v1.md').resolve()),
        'short_briefing': str((run_dir / 'claim_controlled_briefing_v1.md').resolve()),
        'validation_target': str((run_dir / 'lecture_automation_validation.json').resolve()),
        'canonical_execution_path': [
            str(topic_yaml.resolve()),
            str((run_dir / 'claim_retrieval_summary.json').resolve()),
            str((run_dir / 'claim_map.json').resolve()),
            str((run_dir / 'evidence_grading.json').resolve()),
            str((run_dir / 'claim_controlled_lecture_v1.md').resolve()),
            str((run_dir / 'claim_controlled_briefing_v1.md').resolve()),
            str((run_dir / 'lecture_automation_validation.json').resolve())
        ],
        'entrypoint': str((ROOT / 'claim_control_layer.py').resolve()),
        'topic_thesis_line': topic['topic_text']
    })
    return topic_json, topic_yaml, descriptor


def run_direct(topic: dict, run_dir: Path):
    _, topic_yaml, descriptor = build_topic_files(run_dir, topic)
    proc = subprocess.run([
        'python3', str(ROOT / 'claim_control_layer.py'), str(topic_yaml), str(descriptor)
    ], cwd=str(run_dir), capture_output=True, text=True, timeout=60)
    atomic_write_text(run_dir / 'direct_stdout.log', proc.stdout)
    atomic_write_text(run_dir / 'direct_stderr.log', proc.stderr)
    payload = json.loads(proc.stdout) if proc.stdout.strip() else {'status': 'BLOCKED', 'issues': ['EMPTY_STDOUT']}
    validation = json.loads((run_dir / 'lecture_automation_validation.json').read_text(encoding='utf-8')) if (run_dir / 'lecture_automation_validation.json').exists() else None
    return {'mode': 'direct', 'exit_code': proc.returncode, 'payload': payload, 'validation': validation, 'run_root': str(run_dir.resolve())}


def build_runner_job(topic: dict, run_dir: Path):
    _, topic_yaml, descriptor = build_topic_files(run_dir, topic)
    job_path = run_dir / 'job_spec.json'
    atomic_write_json(job_path, {
        'job_id': f"{topic['topic_id']}_runner_job",
        'goal': f"Run {topic['topic_id']} through isolated runner path",
        'status': 'pending',
        'current_checkpoint': 'current_state_inventory',
        'retry_count': 0,
        'resume_count': 0,
        'recovery_count': 0,
        'checkpoints': [
            'current_state_inventory', 'runner_implementation', 'isolated_run_execution', 'resume_retry_validation', 'final_completion'
        ],
        'command': f'python3 {ROOT / "claim_control_layer.py"}',
        'canonical_descriptor': str(descriptor.resolve()),
        'canonical_topic_spec': str(topic_yaml.resolve())
    })
    return job_path


def run_runner(topic: dict, run_dir: Path):
    job_path = build_runner_job(topic, run_dir)
    proc = subprocess.run([
        'python3', str(RUNNER_ROOT / 'run_single_job.py'), str(job_path)
    ], cwd=str(RUNNER_ROOT), capture_output=True, text=True, timeout=120)
    atomic_write_text(run_dir / 'runner_stdout.log', proc.stdout)
    atomic_write_text(run_dir / 'runner_stderr.log', proc.stderr)
    payload = json.loads(proc.stdout) if proc.stdout.strip() else {'status': 'BLOCKED', 'reason': 'EMPTY_STDOUT'}
    return {'mode': 'runner', 'exit_code': proc.returncode, 'payload': payload, 'run_root': payload.get('run_dir')}


def collect_validation(item):
    if item['mode'] == 'direct':
        return item['result'].get('validation') or {}
    run_root = Path(item['run_root'])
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
    direct_budget = 2
    direct_used = 0
    previous_group = None
    for group in spec['groups']:
        group_name = group['domain_group']
        if previous_group and previous_group != group_name:
            log_event(events_path, {'event': 'group_transition_cache_reset', 'from': previous_group, 'to': group_name})
        previous_group = group_name
        for topic in group['topics']:
            topic = dict(topic)
            topic['domain_group'] = group_name
            run_dir = bench_root / topic['topic_id']
            run_dir.mkdir(parents=True, exist_ok=True)
            log_event(events_path, {'event': 'topic_start', 'topic_id': topic['topic_id'], 'topic_class': topic['topic_class'], 'domain_group': group_name})
            if direct_used < direct_budget and topic['topic_class'] in ('mechanism', 'limitations'):
                result = run_direct(topic, run_dir)
                direct_used += 1
            else:
                result = run_runner(topic, run_dir)
            validation = collect_validation({'mode': result['mode'], 'result': result, 'run_root': result.get('run_root')})
            status = validation.get('status') or (result.get('payload') or {}).get('status', 'BLOCKED')
            results.append({
                'topic_id': topic['topic_id'],
                'topic_class': topic['topic_class'],
                'domain_group': group_name,
                'status': status,
                'mode': result['mode'],
                'run_root': result.get('run_root'),
                'result': result,
                'validation': validation
            })
            log_event(events_path, {'event': 'topic_done', 'topic_id': topic['topic_id'], 'status': status, 'mode': result['mode']})
    atomic_write_json(bench_root / 'benchmark_results.json', results)
    print(json.dumps({'benchmark_root': str(bench_root), 'results': results}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
