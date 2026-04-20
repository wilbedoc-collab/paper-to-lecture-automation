#!/usr/bin/env python3
import json
import os
import subprocess
import time
from pathlib import Path

ROOT = Path('/Users/ahnbot/.openclaw/workspace/thesis_foundry').resolve()
ENTRY = Path('/Users/ahnbot/openclaw-stack/bin/oc-nanobot-python').resolve()
RUNNER = Path('/Users/ahnbot/.openclaw/workspace/macminibot_runner_mvp/run_single_job.py').resolve()
JOB = Path('/Users/ahnbot/.openclaw/workspace/macminibot_runner_mvp/sample_job_recoverable.json').resolve()
OUT_ROOT = ROOT / 'tmp' / 'nanobot_recovery_proof'


def atomic_write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    with tmp.open('w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def main():
    run_dir = OUT_ROOT / time.strftime('%Y%m%d_%H%M%S')
    run_dir.mkdir(parents=True, exist_ok=True)
    contract = {
        'run_id': run_dir.name,
        'script_path': str(RUNNER),
        'args': [str(JOB)],
        'run_root': str(run_dir.resolve()),
        'timeout_sec': 120,
        'expected_outputs': [str((run_dir / 'result_summary.json').resolve())],
        'retry_policy': {'attempt': 1},
        'env_policy': {'inherit': False, 'allow': {}},
        'result_summary_path': str((run_dir / 'result_summary.json').resolve()),
        'stdout_cap_bytes': 65536,
        'stderr_cap_bytes': 65536,
        'stdout_cap_lines': 400,
        'stderr_cap_lines': 400,
        'memory_limit_mb': 512
    }
    contract_path = run_dir / 'contract.json'
    atomic_write_json(contract_path, contract)
    proc = subprocess.run(['python3', str(ENTRY), str(contract_path)], capture_output=True, text=True, timeout=180)
    result = {
        'exit_code': proc.returncode,
        'stdout': proc.stdout,
        'stderr': proc.stderr,
        'summary': json.loads(proc.stdout) if proc.stdout.strip() else None
    }
    atomic_write_json(run_dir / 'recovery_proof_result.json', result)
    print(json.dumps({'run_dir': str(run_dir), 'result': result}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
