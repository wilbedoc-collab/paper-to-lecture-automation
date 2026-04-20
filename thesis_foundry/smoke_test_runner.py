#!/usr/bin/env python3
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INTAKE = ROOT / '01_intake'
TARGET = INTAKE / 'ranked_query_payload.json'
CASES = [
    'ranked_query_payload_valid_mechanism.json',
    'ranked_query_payload_invalid.json',
    'ranked_query_payload_valid_comparison.json',
]

for name in CASES:
    shutil.copyfile(INTAKE / name, TARGET)
    proc = subprocess.run(
        ['python3', 'thesis_query_builder.py'],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    print(f'===== CASE:{name} =====')
    print(f'EXIT_CODE={proc.returncode}')
    print('--- STDOUT ---')
    print(proc.stdout.strip())
    print('--- STDERR ---')
    print(proc.stderr.strip())
