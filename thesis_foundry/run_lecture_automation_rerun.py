#!/usr/bin/env python3
import json
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TMP_ROOT = ROOT / 'tmp' / 'lecture_automation_rerun'
FILES_TO_COPY = [
    'claim_control_layer.py',
    '01_intake/topic_spec.yaml',
    '06_claim_control/lecture_automation_canonical_path.json',
]


def prepare_run_dir():
    run_dir = TMP_ROOT / time.strftime('rerun_%Y%m%d_%H%M%S')
    run_dir.mkdir(parents=True, exist_ok=True)
    for rel in FILES_TO_COPY:
        src = ROOT / rel
        dst = run_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    descriptor = run_dir / '06_claim_control' / 'lecture_automation_canonical_path.json'
    descriptor_data = json.loads(descriptor.read_text(encoding='utf-8'))
    descriptor_data['contract_name'] = 'lecture_claim_control_descriptor_v1'
    descriptor_data['input_topic'] = str((run_dir / '01_intake' / 'topic_spec.yaml').resolve())
    descriptor_data['retrieval_summary'] = str((run_dir / 'claim_retrieval_summary.json').resolve())
    descriptor_data['claim_decomposition'] = str((run_dir / 'claim_map.json').resolve())
    descriptor_data['evidence_grading'] = str((run_dir / 'evidence_grading.json').resolve())
    descriptor_data['lecture_draft'] = str((run_dir / 'claim_controlled_lecture_v1.md').resolve())
    descriptor_data['short_briefing'] = str((run_dir / 'claim_controlled_briefing_v1.md').resolve())
    descriptor_data['validation_target'] = str((run_dir / 'lecture_automation_validation.json').resolve())
    descriptor_data['canonical_execution_path'] = [
        descriptor_data['input_topic'],
        descriptor_data['retrieval_summary'],
        descriptor_data['claim_decomposition'],
        descriptor_data['evidence_grading'],
        descriptor_data['lecture_draft']
    ]
    descriptor_data['entrypoint'] = str((run_dir / 'claim_control_layer.py').resolve())
    descriptor_data['topic_thesis_line'] = 'ECM 접촉면 감소와 세포 노화의 연관성을 검토하고, ECM 접촉면 확대 전략이 항노화 개입 가설로 어느 수준까지 방어 가능한지 평가한다.'
    descriptor.write_text(json.dumps(descriptor_data, ensure_ascii=False, indent=2), encoding='utf-8')
    return run_dir, descriptor


def main():
    run_dir, descriptor = prepare_run_dir()
    proc = subprocess.run(
        ['python3', str(run_dir / 'claim_control_layer.py'), str(run_dir / '01_intake' / 'topic_spec.yaml'), str(descriptor)],
        cwd=run_dir,
        capture_output=True,
        text=True,
        timeout=60,
    )
    (run_dir / 'stdout.txt').write_text(proc.stdout, encoding='utf-8')
    (run_dir / 'stderr.txt').write_text(proc.stderr, encoding='utf-8')
    produced = []
    for rel in ['claim_retrieval_summary.json', 'claim_map.json', 'evidence_grading.json', 'claim_controlled_lecture_v1.md', 'claim_controlled_briefing_v1.md']:
        p = run_dir / rel
        if p.exists():
            produced.append(str(p))
    validation = {
        'status': 'PASS' if proc.returncode == 0 and len(produced) == 5 else 'WARN',
        'run_dir': str(run_dir),
        'exit_code': proc.returncode,
        'produced': produced,
        'stdout_json': json.loads(proc.stdout) if proc.stdout.strip() else None,
        'stderr_preview': proc.stderr[:500],
    }
    (run_dir / 'rerun_result.json').write_text(json.dumps(validation, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(validation, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
