#!/usr/bin/env python3
import json
import os
import time
from pathlib import Path
import subprocess

ROOT = Path('/Users/ahnbot/.openclaw/workspace/thesis_foundry').resolve()
OUT_ROOT = ROOT / 'tmp' / 'nanobot_execution_layer_checks'
ENTRY = Path('/Users/ahnbot/openclaw-stack/bin/oc-nanobot-python').resolve()


def atomic_write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    with tmp.open('w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def make_contract(run_dir: Path, script_path: str, args: list, expected_outputs: list, timeout_sec: int = 60):
    run_id = run_dir.name
    contract = {
        'run_id': run_id,
        'script_path': script_path,
        'args': args,
        'run_root': str(run_dir.resolve()),
        'timeout_sec': timeout_sec,
        'expected_outputs': expected_outputs,
        'retry_policy': {'attempt': 0},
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
    return contract_path


def run_contract(contract_path: Path):
    proc = subprocess.run(['python3', str(ENTRY), str(contract_path)], capture_output=True, text=True, timeout=120)
    return {'exit_code': proc.returncode, 'stdout': proc.stdout, 'stderr': proc.stderr, 'summary': json.loads(proc.stdout) if proc.stdout.strip() else None}


def main():
    batch_root = OUT_ROOT / time.strftime('%Y%m%d_%H%M%S')
    batch_root.mkdir(parents=True, exist_ok=True)
    rerun_dir = batch_root / 'lecture_rerun_pass'
    rerun_dir.mkdir()
    rerun_contract = make_contract(
        rerun_dir,
        '/Users/ahnbot/.openclaw/workspace/thesis_foundry/run_lecture_automation_rerun.py',
        [],
        [str(rerun_dir / 'result_summary.json')],
        90
    )
    fail_script = rerun_dir.parent / 'controlled_failure.py'
    fail_script.write_text('import sys\nprint("controlled fail")\nsys.exit(3)\n', encoding='utf-8')
    fail_dir = batch_root / 'controlled_failure'
    fail_dir.mkdir()
    fail_contract = make_contract(fail_dir, str(fail_script), [], [str(fail_dir / 'nonexistent.txt')], 30)
    results = {
        'pass_run': run_contract(rerun_contract),
        'controlled_failure': run_contract(fail_contract)
    }
    atomic_write_json(batch_root / 'execution_layer_check_results.json', results)
    print(json.dumps({'batch_root': str(batch_root), 'results': results}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
