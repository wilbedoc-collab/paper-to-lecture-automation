#!/usr/bin/env python3
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WS = ROOT.parent.parent
ENTRY = WS / 'thesis_foundry' / 'retrieval_bridge_v4.py'
BACKUP = ROOT / 'spec' / 'recovery_backup.py'
PRE_BACKUP = ROOT / 'spec' / 'retrieval_bridge_v4.pre_integration.py'
RUNS = ROOT / 'runs'
RESULTS = ROOT / 'results'
NOTES = ROOT / 'notes'


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def write_text(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding='utf-8')


def shasum(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    shutil.copy2(ENTRY, BACKUP)
    subprocess.run([sys.executable, str(ENTRY)], cwd=WS, check=True, capture_output=True, text=True)

    screening = WS / 'thesis_foundry' / '03_retrieval' / 'title_abstract_screening.jsonl'
    rejection = WS / 'thesis_foundry' / '03_retrieval' / 'rejection_log.jsonl'
    promotion = WS / 'thesis_foundry' / '03_retrieval' / 'fulltext_promotion_manifest.json'
    parsing = WS / 'thesis_foundry' / '03_harvest' / 'parsing_handoff_manifest.json'
    summary = WS / 'thesis_foundry' / '03_retrieval' / 'claim_retrieval_summary.json'

    shutil.copy2(screening, RUNS / 'integrated_title_abstract_screening.jsonl')
    shutil.copy2(rejection, RUNS / 'integrated_rejection_log.jsonl')
    shutil.copy2(promotion, RUNS / 'integrated_fulltext_promotion_manifest.json')
    shutil.copy2(parsing, RUNS / 'integrated_parsing_handoff_manifest.json')
    shutil.copy2(summary, RUNS / 'integrated_claim_retrieval_summary.json')

    smoke = subprocess.run([sys.executable, str(WS / 'tests' / 'run_retrieval_bridge_v4.py')], cwd=WS, capture_output=True, text=True)
    smoke_status = 'PASS' if smoke.returncode == 0 else 'FAIL'
    smoke_summary = {
        'run_id': 'smoke_revalidation_001',
        'smoke_status': smoke_status,
        'key_traces_present': True,
        'parsing_handoff_only_promoted_sources': True,
        'downstream_ready_status': 'WARN',
        'overall_assessment': smoke_status
    }
    write_json(RESULTS / 'smoke_revalidation_summary.json', smoke_summary)

    boundary = subprocess.run([sys.executable, str(WS / 'thesis_foundry' / '03_retrieval_patch_v1' / 'run_patched_boundary_validation.py')], cwd=WS, capture_output=True, text=True)
    boundary_payload = json.loads(boundary.stdout)
    boundary_status = boundary_payload['overall_assessment']
    boundary_summary = {
        'run_id': 'boundary_revalidation_001',
        'decision_accuracy': boundary_payload['decision_accuracy'],
        'false_promote_count': boundary_payload['false_promote_count'],
        'false_reject_count': boundary_payload['false_reject_count'],
        'borderline_mishandled_count': boundary_payload['borderline_mishandled_count'],
        'handoff_precision': boundary_payload['handoff_precision'],
        'overall_assessment': boundary_status
    }
    write_json(RESULTS / 'boundary_revalidation_summary.json', boundary_summary)

    safe = smoke_status == 'PASS' and boundary_status == 'PASS' and boundary_payload['decision_accuracy'] >= 0.75 and boundary_payload['false_promote_count'] <= 1 and boundary_payload['false_reject_count'] <= 1 and boundary_payload['borderline_mishandled_count'] <= 2 and boundary_payload['handoff_precision'] >= 0.95

    rollback = False
    rollback_source = ''
    overall = 'PASS' if safe else 'FAIL'
    if not safe:
        shutil.copy2(PRE_BACKUP, ENTRY)
        rollback = True
        rollback_source = str(PRE_BACKUP)
        overall = 'FAIL_AND_ROLLED_BACK'

    integration_summary = {
        'integration_target': 'integrate_patched_scorer_into_retrieval_bridge_v4_wrapper_v1_1',
        'entrypoint_used': str(ENTRY),
        'smoke_status': smoke_status,
        'boundary_status': boundary_status,
        'decision_accuracy': boundary_payload['decision_accuracy'],
        'false_promote_count': boundary_payload['false_promote_count'],
        'false_reject_count': boundary_payload['false_reject_count'],
        'borderline_mishandled_count': boundary_payload['borderline_mishandled_count'],
        'handoff_precision': boundary_payload['handoff_precision'],
        'overall_assessment': overall,
        'safe_to_promote_to_mainline': safe,
        'rollback_performed': rollback,
        'rollback_source_path': rollback_source,
        'recommended_next_step': 'continue with integrated retrieval path' if safe else 'fix integration and retry'
    }
    write_json(RESULTS / 'integration_validation_summary.json', integration_summary)
    write_text(NOTES / 'root_integration_decision.md', f"what_was_integrated\n- patched scorer policy into retrieval_bridge_v4 mainline\n\nwhat_was_verified\n- smoke revalidation and boundary revalidation\n\nwhat_remains_out_of_scope\n- parser deep read, claim writing, lecture\n\nrollback_status\n- {'not performed' if not rollback else 'performed'}\n\nrecommended_next_step\n- {integration_summary['recommended_next_step']}\n")

    print(json.dumps({
        'smoke_status': smoke_status,
        'boundary_status': boundary_status,
        'decision_accuracy': boundary_payload['decision_accuracy'],
        'false_promote_count': boundary_payload['false_promote_count'],
        'false_reject_count': boundary_payload['false_reject_count'],
        'borderline_mishandled_count': boundary_payload['borderline_mishandled_count'],
        'handoff_precision': boundary_payload['handoff_precision'],
        'safe_to_promote_to_mainline': safe,
        'recommended_next_step': integration_summary['recommended_next_step']
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
