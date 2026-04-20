#!/usr/bin/env python3
import json
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INTAKE = ROOT / '01_intake' / 'topic_spec_normalized.json'
PAYLOAD = ROOT / '01_intake' / 'ranked_query_payload.json'
VALIDATED = ROOT / '01_intake' / 'ranked_query_payload_validated.json'
OUTPUT_DIR = ROOT / '02_queries'
TMP_ROOT = ROOT / 'tmp' / 'e2e_query_generation'
FIXTURES = ROOT / 'tests' / 'fixtures' / 'query_generation_e2e'
EXPECTED_FILES = [
    'queries_support.json',
    'queries_counter.json',
    'queries_comparison_core.json',
    'queries_comparison_counter.json',
    'queries_proxy_support.json',
]
CASE_SPECS = [
    {
        'case_name': 'mechanism',
        'input_fixture': 'mechanism_topic_spec_normalized.json',
        'expected_failure': False,
        'required_files': ['queries_support.json', 'queries_counter.json'],
    },
    {
        'case_name': 'comparison',
        'input_fixture': 'comparison_topic_spec_normalized.json',
        'expected_failure': False,
        'required_files': EXPECTED_FILES,
    },
    {
        'case_name': 'invalid',
        'input_fixture': 'invalid_topic_spec_normalized.json',
        'expected_failure': True,
        'required_files': [],
    },
]


def run_cmd(command, cwd):
    return subprocess.run(command, cwd=str(cwd), capture_output=True, text=True)


def copy_if_exists(src: Path, dst: Path):
    if src.exists():
        shutil.copy2(src, dst)
        return True
    return False


def cleanup_workspace_outputs():
    for path in [PAYLOAD, VALIDATED]:
        if path.exists():
            path.unlink()
    for name in EXPECTED_FILES:
        path = OUTPUT_DIR / name
        if path.exists():
            path.unlink()


def execute_case(run_dir: Path, case_spec: dict) -> dict:
    case_dir = run_dir / case_spec['case_name']
    input_dir = case_dir / 'input'
    input_dir.mkdir(parents=True, exist_ok=True)
    raw_stdout = case_dir / 'raw_stdout.txt'
    raw_stderr = case_dir / 'raw_stderr.txt'
    fixture_path = FIXTURES / case_spec['input_fixture']

    case_summary = {
        'case_name': case_spec['case_name'],
        'input_fixture': str(fixture_path),
        'generation_success': False,
        'line_extraction_success': False,
        'payload_written': False,
        'validator_passed': False,
        'validated_payload_written': False,
        'builder_success': False,
        'produced_files': [],
        'expected_failure': case_spec['expected_failure'],
        'final_status': 'fail',
        'errors': [],
        'quality': {},
        'quality_log_before_after': {},
    }

    shutil.copy2(fixture_path, input_dir / 'topic_spec_normalized.json')
    shutil.copy2(fixture_path, INTAKE)
    cleanup_workspace_outputs()

    gen = run_cmd(['python3', 'direct_backend_query_expander.py'], ROOT)
    raw_stdout.write_text(gen.stdout or '', encoding='utf-8')
    raw_stderr.write_text(gen.stderr or '', encoding='utf-8')
    case_summary['generation_success'] = gen.returncode == 0
    lines = []
    if gen.stdout.strip():
        try:
            gen_json = json.loads(gen.stdout.strip())
            lines = gen_json.get('lines') or []
            case_summary['quality'] = gen_json.get('quality') or {}
        except Exception:
            pass
    case_summary['line_extraction_success'] = len(lines) >= 1
    if case_spec['case_name'] in ('mechanism', 'comparison'):
        case_summary['quality_log_before_after'] = {
            'before': 'baseline_not_captured_in_runner',
            'after': case_summary['quality'],
        }

    case_summary['payload_written'] = copy_if_exists(PAYLOAD, case_dir / 'ranked_query_payload.json')

    val = run_cmd(['python3', 'validate_generated_queries.py'], ROOT)
    with raw_stdout.open('a', encoding='utf-8') as f:
        if val.stdout:
            f.write('\n[validator_stdout]\n' + val.stdout)
    with raw_stderr.open('a', encoding='utf-8') as f:
        if val.stderr:
            f.write('\n[validator_stderr]\n' + val.stderr)
    case_summary['validator_passed'] = val.returncode == 0
    case_summary['validated_payload_written'] = copy_if_exists(VALIDATED, case_dir / 'ranked_query_payload_validated.json')

    builder = run_cmd(['python3', 'thesis_query_builder.py'], ROOT)
    with raw_stdout.open('a', encoding='utf-8') as f:
        if builder.stdout:
            f.write('\n[builder_stdout]\n' + builder.stdout)
    with raw_stderr.open('a', encoding='utf-8') as f:
        if builder.stderr:
            f.write('\n[builder_stderr]\n' + builder.stderr)
    case_summary['builder_success'] = builder.returncode == 0

    produced = []
    for name in EXPECTED_FILES:
        if copy_if_exists(OUTPUT_DIR / name, case_dir / name):
            produced.append(name)
    case_summary['produced_files'] = produced

    if case_spec['expected_failure']:
        reasons = []
        if not case_summary['generation_success']:
            reasons.append('generation_failed_as_expected')
        if not case_summary['validator_passed']:
            reasons.append('validator_failed_as_expected')
        if not case_summary['builder_success']:
            reasons.append('builder_failed_as_expected')
        if reasons:
            case_summary['errors'].extend(reasons)
            case_summary['final_status'] = 'pass'
        else:
            case_summary['errors'].append('invalid_case_unexpected_success')
    else:
        if not case_summary['generation_success']:
            case_summary['errors'].append('generation_failed')
        if not case_summary['line_extraction_success']:
            case_summary['errors'].append('line_extraction_failed')
        if not case_summary['payload_written']:
            case_summary['errors'].append('payload_not_written')
        if not case_summary['validator_passed']:
            case_summary['errors'].append('validator_failed')
        if not case_summary['validated_payload_written']:
            case_summary['errors'].append('validated_payload_not_written')
        if not case_summary['builder_success']:
            case_summary['errors'].append('builder_failed')
        missing_required = [name for name in case_spec['required_files'] if name not in produced]
        if missing_required:
            case_summary['errors'].append(f'missing_required_files: {missing_required}')
        if not case_summary['errors']:
            case_summary['final_status'] = 'pass'

    (case_dir / 'summary.json').write_text(json.dumps(case_summary, ensure_ascii=False, indent=2), encoding='utf-8')
    return case_summary


def main():
    started = time.time()
    run_id = f'e2e_{time.strftime("%Y%m%d_%H%M%S")}_{uuid.uuid4().hex[:6]}'
    run_dir = TMP_ROOT / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    summary = {
        'run_id': run_id,
        'overall_status': 'fail',
        'cases': [],
        'duration_sec': None,
    }

    for case_spec in CASE_SPECS:
        summary['cases'].append(execute_case(run_dir, case_spec))

    summary['overall_status'] = 'pass' if all(case['final_status'] == 'pass' for case in summary['cases']) else 'fail'
    summary['duration_sec'] = round(time.time() - started, 3)
    (run_dir / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary['overall_status'] == 'pass' else 1


if __name__ == '__main__':
    sys.exit(main())
