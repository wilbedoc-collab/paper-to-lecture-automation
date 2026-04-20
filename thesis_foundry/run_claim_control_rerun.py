#!/usr/bin/env python3
import json
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TMP_ROOT = ROOT / 'tmp' / 'claim_control_rerun'
SRC_TOPIC = ROOT / '01_intake' / 'topic_spec.yaml'
FILES_TO_COPY = [
    'claim_control_layer.py',
    '01_intake/topic_spec.yaml',
]
OUTPUTS = [
    '03_retrieval/claim_retrieval_summary.json',
    '06_claim_control/claim_map.json',
    '06_claim_control/evidence_grading.json',
    '06_claim_control/canonical_execution_path.json',
    '07_drafting/claim_controlled_lecture_v1.md',
]


def prepare_run_dir():
    run_dir = TMP_ROOT / time.strftime('rerun_%Y%m%d_%H%M%S')
    run_dir.mkdir(parents=True, exist_ok=True)
    for rel in FILES_TO_COPY:
        src = ROOT / rel
        dst = run_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    return run_dir


def main():
    run_dir = prepare_run_dir()
    proc = subprocess.run(
        ['python3', 'claim_control_layer.py'],
        cwd=run_dir,
        capture_output=True,
        text=True,
    )
    (run_dir / 'stdout.txt').write_text(proc.stdout, encoding='utf-8')
    (run_dir / 'stderr.txt').write_text(proc.stderr, encoding='utf-8')
    produced = []
    for rel in OUTPUTS:
        if (run_dir / rel).exists():
            produced.append(rel)
    result = {
        'run_dir': str(run_dir),
        'exit_code': proc.returncode,
        'produced_outputs': produced,
        'stdout_json': json.loads(proc.stdout) if proc.stdout.strip() else None,
        'stderr_preview': proc.stderr[:500],
        'status': 'PASS' if proc.returncode == 0 and len(produced) == len(OUTPUTS) else 'WARN'
    }
    (run_dir / 'rerun_result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
