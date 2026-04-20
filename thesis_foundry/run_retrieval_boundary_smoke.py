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
HARVEST_DIR = ROOT / '03_harvest'
TMP_ROOT = ROOT / 'tmp' / 'retrieval_boundary'
FIXTURES = ROOT / 'tests' / 'fixtures' / 'query_generation_e2e'
CASE_SPECS = [
    ('mechanism', 'mechanism_topic_spec_normalized.json'),
    ('comparison', 'comparison_topic_spec_normalized.json'),
]


def run_cmd(command, cwd):
    return subprocess.run(command, cwd=str(cwd), capture_output=True, text=True)


def cleanup_outputs():
    for p in [PAYLOAD, VALIDATED]:
        if p.exists():
            p.unlink()
    if HARVEST_DIR.exists():
        shutil.rmtree(HARVEST_DIR)
    for p in OUTPUT_DIR.glob('queries_*.json'):
        p.unlink()


def copy_if_exists(src: Path, dst: Path):
    if src.exists():
        shutil.copy2(src, dst)
        return True
    return False


def build_retrieval_summary(case_dir: Path) -> dict:
    dedup_path = HARVEST_DIR / 'deduped_metadata.json'
    harvest_summary_path = HARVEST_DIR / 'harvest_summary.json'
    if harvest_summary_path.exists():
        summary = json.loads(harvest_summary_path.read_text(encoding='utf-8'))
    else:
        summary = {
            'support_queries_input_count': 0,
            'counter_queries_input_count': 0,
            'comparison_queries_input_count': 0,
            'proxy_queries_input_count': 0,
            'total_queries_before_dedup': 0,
            'total_queries_after_dedup': 0,
            'submitted_query_samples': [],
            'retrieved_count': 0,
            'deduped_records': 0,
        }
    rows = json.loads(dedup_path.read_text(encoding='utf-8')) if dedup_path.exists() else []
    titles = ' '.join((row.get('Title') or '') for row in rows).lower()
    relevance = []
    noise = []
    for token in ['matrix', 'ecm', 'dermal', 'wound', 'regeneration', 'fibroblast', 'sheet', 'particulate']:
        if token in titles:
            relevance.append(token)
    for token in ['unrelated', 'dental', 'cardiac valve', 'bone cement']:
        if token in titles:
            noise.append(token)
    summary['relevance_signals'] = sorted(set(relevance))
    summary['noise_signals'] = sorted(set(noise))
    (case_dir / 'retrieval_summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    return summary


def main():
    run_id = f'retrieval_{time.strftime("%Y%m%d_%H%M%S")}_{uuid.uuid4().hex[:6]}'
    run_dir = TMP_ROOT / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    overall = {'run_id': run_id, 'cases': [], 'overall_status': 'fail'}

    for case_name, fixture_name in CASE_SPECS:
        case_dir = run_dir / case_name
        case_dir.mkdir(parents=True, exist_ok=True)
        cleanup_outputs()
        shutil.copy2(FIXTURES / fixture_name, INTAKE)

        steps = []
        for cmd in [
            ['python3', 'direct_backend_query_expander.py'],
            ['python3', 'validate_generated_queries.py'],
            ['python3', 'thesis_query_builder.py'],
            ['python3', 'evidence_harvester.py'],
        ]:
            res = run_cmd(cmd, ROOT)
            steps.append({'cmd': ' '.join(cmd), 'returncode': res.returncode, 'stdout': res.stdout, 'stderr': res.stderr})
            if res.returncode != 0:
                break

        for name in ['ranked_query_payload.json', 'ranked_query_payload_validated.json']:
            copy_if_exists(ROOT / '01_intake' / name, case_dir / name)
        for path in OUTPUT_DIR.glob('queries_*.json'):
            copy_if_exists(path, case_dir / path.name)
        for path in HARVEST_DIR.glob('*.json'):
            copy_if_exists(path, case_dir / path.name)

        retrieval_summary = build_retrieval_summary(case_dir)
        case_summary = {
            'case_name': case_name,
            'steps': [{'cmd': s['cmd'], 'returncode': s['returncode']} for s in steps],
            'generation_to_retrieval_success': all(s['returncode'] == 0 for s in steps) and len(steps) == 4,
            'retrieval_summary': retrieval_summary,
        }
        (case_dir / 'summary.json').write_text(json.dumps(case_summary, ensure_ascii=False, indent=2), encoding='utf-8')
        overall['cases'].append(case_summary)

    overall['overall_status'] = 'pass' if all(c['generation_to_retrieval_success'] for c in overall['cases']) else 'fail'
    (run_dir / 'summary.json').write_text(json.dumps(overall, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(overall, ensure_ascii=False, indent=2))
    return 0 if overall['overall_status'] == 'pass' else 1


if __name__ == '__main__':
    sys.exit(main())
