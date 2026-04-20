#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROUTER = ROOT / '00_router' / 'question_router_output.json'
CLAIM = ROOT / '00_router' / 'claim_strength_assessment.json'
MODE = ROOT / '00_router' / 'mode_selection.json'
BOUNDARY = ROOT / '08_guard' / 'boundary_guard_report.json'
OUT = ROOT / '00_router' / 'thesis_target_guard_report.json'


def main():
    router = json.loads(ROUTER.read_text(encoding='utf-8'))
    claim = json.loads(CLAIM.read_text(encoding='utf-8'))
    mode = json.loads(MODE.read_text(encoding='utf-8'))
    boundary = json.loads(BOUNDARY.read_text(encoding='utf-8')) if BOUNDARY.exists() else {}

    report = {
        'thesis_alignment_risk': boundary.get('thesis_alignment_risk', 0),
        'claim_strength_mismatch_risk': 1 if claim.get('claim_strength_level') == 'hypothesis_level' and boundary.get('core_claim_overreach', 0) else 0,
        'proxy_drift_risk': boundary.get('proxy_drift_risk', 0),
        'conclusion_scope_overreach': boundary.get('core_claim_overreach', 0),
        'domain_extension_risk': boundary.get('anti_aging_extension_risk', 0),
        'wording_band_violation': boundary.get('superiority_drift', 0) or boundary.get('claim_strength_drift', 0),
        'mode_misrouting_risk': 0 if mode.get('selected_mode') == claim.get('draft_mode') else 1,
        'primary_question_type': router.get('primary_question_type'),
        'selected_mode': mode.get('selected_mode')
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
