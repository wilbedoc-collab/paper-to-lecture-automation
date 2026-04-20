#!/usr/bin/env python3
import json
import shutil
import subprocess
import sys
import traceback
from datetime import datetime
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent
WORKSPACE_ROOT = ROOT.parent
FIXTURE_DIR = ROOT / 'tests' / 'fixtures' / 'builder_smoke'
TMP_PARENT = ROOT / 'tmp'
TMP_ROOT = TMP_PARENT / 'smoke_builder'

CASES = [
    {
        'case_name': 'valid_mechanism',
        'fixture_path': FIXTURE_DIR / 'valid_mechanism_ranked.json',
        'expected_files': ['queries_support.json', 'queries_counter.json'],
        'allowed_extra_files': [
            'queries_comparison_core.json',
            'queries_comparison_counter.json',
            'queries_proxy_support.json',
        ],
        'required_exit_code': 0,
        'require_validation_header': False,
    },
    {
        'case_name': 'invalid',
        'fixture_path': FIXTURE_DIR / 'invalid_ranked.json',
        'expected_files': [],
        'allowed_extra_files': [],
        'required_exit_code': 1,
        'require_validation_header': True,
    },
    {
        'case_name': 'valid_comparison',
        'fixture_path': FIXTURE_DIR / 'valid_comparison_ranked.json',
        'expected_files': [
            'queries_support.json',
            'queries_counter.json',
            'queries_comparison_core.json',
            'queries_comparison_counter.json',
            'queries_proxy_support.json',
        ],
        'allowed_extra_files': [],
        'required_exit_code': 0,
        'require_validation_header': False,
    },
]

THESIS_FOUNDRY_FILES = [
    'thesis_query_builder.py',
    '01_intake',
]

SHARED_FILES = [
    'query_contract_v1_2.py',
    'query_contract_validator.py',
]


def now_stamp() -> str:
    return datetime.now().strftime('%Y%m%d_%H%M%S')


def write_fallback_summary(error_type: str, error_message: str, tb_text: str = ''):
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    summary = {
        'overall_status': 'fail',
        'error_type': error_type,
        'error_message': error_message,
        'generated_at': datetime.now().isoformat(),
        'runner_path': str((ROOT / 'run_builder_smoke.py').resolve()),
        'traceback': tb_text,
        'cases': [],
    }
    (TMP_ROOT / 'smoke_summary.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )


def backup_previous_artifacts() -> Optional[str]:
    if not TMP_ROOT.exists():
        return None
    backup_path = TMP_PARENT / f'smoke_builder_{now_stamp()}'
    shutil.move(str(TMP_ROOT), str(backup_path))
    return str(backup_path.relative_to(ROOT))


def copy_required_tree(src: Path, dst: Path):
    if src.is_dir():
        shutil.copytree(src, dst)
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def prepare_case_workspace(case_name: str) -> Path:
    case_root = TMP_ROOT / case_name
    if case_root.exists():
        shutil.rmtree(case_root)
    case_root.mkdir(parents=True, exist_ok=True)

    for rel in THESIS_FOUNDRY_FILES:
        src = ROOT / rel
        dst = case_root / rel
        copy_required_tree(src, dst)

    shared_src_root = WORKSPACE_ROOT / 'router_orchestrator' / '02_shared'
    shared_dst_root = TMP_ROOT / 'router_orchestrator' / '02_shared'
    shared_dst_root.mkdir(parents=True, exist_ok=True)
    for name in SHARED_FILES:
        copy_required_tree(shared_src_root / name, shared_dst_root / name)

    return case_root


def run_case(case: dict) -> dict:
    case_root = prepare_case_workspace(case['case_name'])
    intake_dir = case_root / '01_intake'
    fixture_target = intake_dir / 'ranked_query_payload.json'
    shutil.copyfile(case['fixture_path'], fixture_target)

    proc = subprocess.run(
        ['python3', 'thesis_query_builder.py'],
        cwd=case_root,
        capture_output=True,
        text=True,
    )

    stdout_path = case_root / 'stdout.txt'
    stderr_path = case_root / 'stderr.txt'
    stdout_path.write_text(proc.stdout, encoding='utf-8')
    stderr_path.write_text(proc.stderr, encoding='utf-8')

    out_dir = case_root / '02_queries'
    produced_files = sorted([p.name for p in out_dir.glob('*.json')]) if out_dir.exists() else []
    expected_files = case['expected_files']
    allowed_extra_files = case['allowed_extra_files']
    allowed_files = set(expected_files) | set(allowed_extra_files)
    missing_expected_files = sorted([name for name in expected_files if name not in produced_files])
    unexpected_files = sorted([name for name in produced_files if name not in allowed_files])
    stderr_contains_validation_error = '[query_contract_validation_failed]' in proc.stderr

    passed = True
    if proc.returncode != case['required_exit_code']:
        passed = False
    if case['require_validation_header'] != stderr_contains_validation_error:
        passed = False
    if missing_expected_files:
        passed = False
    if unexpected_files:
        passed = False
    if case['case_name'] == 'invalid' and produced_files:
        passed = False

    return {
        'case_name': case['case_name'],
        'fixture_path': str(case['fixture_path'].relative_to(ROOT)),
        'exit_code': proc.returncode,
        'stdout_path': str(stdout_path.relative_to(ROOT)),
        'stderr_path': str(stderr_path.relative_to(ROOT)),
        'stdout_preview': proc.stdout[:500],
        'stderr_preview': proc.stderr[:500],
        'stderr_contains_validation_error': stderr_contains_validation_error,
        'produced_files': produced_files,
        'expected_files': expected_files,
        'allowed_extra_files': allowed_extra_files,
        'missing_expected_files': missing_expected_files,
        'unexpected_files': unexpected_files,
        'final_status': 'pass' if passed else 'fail',
    }


def preflight() -> dict:
    checks = {
        'python3_available': shutil.which('python3') is not None,
        'thesis_foundry_root_exists': ROOT.exists(),
        'runner_exists': (ROOT / 'run_builder_smoke.py').exists(),
        'fixture_valid_mechanism_exists': (FIXTURE_DIR / 'valid_mechanism_ranked.json').exists(),
        'fixture_invalid_exists': (FIXTURE_DIR / 'invalid_ranked.json').exists(),
        'fixture_valid_comparison_exists': (FIXTURE_DIR / 'valid_comparison_ranked.json').exists(),
    }

    try:
        subprocess.run(
            ['python3', '-c', 'import json, pathlib'],
            check=True,
            capture_output=True,
            text=True,
        )
        checks['minimal_import_check'] = True
    except Exception:
        checks['minimal_import_check'] = False

    return checks


def main() -> int:
    backup_path = backup_previous_artifacts()
    TMP_ROOT.mkdir(parents=True, exist_ok=True)

    preflight_result = preflight()
    if not all(preflight_result.values()):
        summary = {
            'overall_status': 'fail',
            'error_type': 'environment_error',
            'error_message': 'preflight failed',
            'generated_at': datetime.now().isoformat(),
            'runner_path': str((ROOT / 'run_builder_smoke.py').resolve()),
            'previous_artifact_backup_path': backup_path,
            'preflight': preflight_result,
            'cases': [],
        }
        (TMP_ROOT / 'smoke_summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
        print('OVERALL: FAIL')
        return 1

    case_results = [run_case(case) for case in CASES]
    overall_pass = all(result['final_status'] == 'pass' for result in case_results)

    summary = {
        'overall_status': 'pass' if overall_pass else 'fail',
        'hard_crash_fallback_supported': True,
        'previous_artifact_backup_path': backup_path,
        'preflight': preflight_result,
        'cases': case_results,
    }

    summary_path = TMP_ROOT / 'smoke_summary.json'
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')

    for result in case_results:
        print(f"CASE {result['case_name']}: {result['final_status'].upper()}")
    print(f"OVERALL: {'PASS' if overall_pass else 'FAIL'}")

    return 0 if overall_pass else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        tb_text = traceback.format_exc()
        print(tb_text, file=sys.stderr)
        write_fallback_summary('hard_crash', str(exc), tb_text)
        sys.exit(1)
