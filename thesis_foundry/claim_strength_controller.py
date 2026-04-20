#!/usr/bin/env python3
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROUTER = ROOT / '00_router' / 'question_router_output.json'
WEIGHT = ROOT / '06_evidence_weighting' / 'evidence_balance_report.md'
SUPPORT = ROOT / '04_screening' / 'screened_support.csv'
THREAT = ROOT / '05_threat' / 'threat_matrix.csv'
OUT = ROOT / '00_router' / 'claim_strength_assessment.json'


def count_rows(path: Path, predicate=None):
    if not path.exists():
        return 0
    rows = list(csv.DictReader(path.open('r', encoding='utf-8')))
    if predicate is None:
        return len(rows)
    return sum(1 for r in rows if predicate(r))


def main():
    router = json.loads(ROUTER.read_text(encoding='utf-8'))
    primary = router.get('primary_question_type')
    direct_support = count_rows(SUPPORT, lambda r: r.get('evidence_role') == 'direct_comparison_support')
    bridge_support = count_rows(SUPPORT, lambda r: r.get('evidence_role') == 'bridge_support')
    proxy_support = count_rows(SUPPORT, lambda r: r.get('evidence_role') == 'proxy_support')
    serious_challenge = count_rows(THREAT, lambda r: r.get('threat_level') == 'serious_challenge')

    level = 'insufficient'
    allowed = []
    disallowed = []
    structural = []
    supporting = []
    limiting = []
    draft_mode = 'standard_thesis_mode'

    if primary == 'comparison_thesis':
        if direct_support == 0:
            level = 'hypothesis_level'
            draft_mode = 'hypothetical_domain'
            structural.append('head_to_head_absence')
            supporting.extend(['bridge-level support present' if bridge_support else 'bridge support weak', 'proxy biology support present' if proxy_support else 'proxy support weak'])
            limiting.extend(['direct head-to-head comparison absent'])
            allowed = ['format-dependent difference hypothesis', 'distinct interaction profile possibility', 'regeneration discussion at bridge level']
            disallowed = ['direct superiority claim', 'direct anti-aging efficacy claim', 'evidence favors A over B']
        elif direct_support >= 3 and serious_challenge == 0:
            level = 'comparative_support'
            draft_mode = 'comparison_limited'
            supporting.extend(['direct comparison support present', 'bridge support present'])
            allowed = ['may show a distinct profile', 'may be advantageous under some conditions']
            disallowed = ['clearly superior', 'proves better']
        else:
            level = 'bridge_supported'
            draft_mode = 'comparison_limited'
            supporting.extend(['bridge support present'])
            limiting.extend(['comparison axis not fully covered'])
            allowed = ['directionally supported at bridge level']
            disallowed = ['is superior to', 'better than']
    elif primary == 'mechanistic_thesis':
        level = 'mechanistic_support'
        draft_mode = 'mechanistic_interpretation_mode'
        allowed = ['biologically plausible', 'mechanistically supported']
        disallowed = ['clinically beneficial', 'superior in regeneration']
    elif primary == 'trend_mapping_question':
        level = 'insufficient'
        draft_mode = 'trend_mapping_mode'
    elif primary == 'exploratory_question':
        level = 'hypothesis_level'
        draft_mode = 'exploratory_mapping_mode'
    elif primary == 'clinical_efficacy_thesis':
        level = 'insufficient'
        draft_mode = 'clinical_efficacy_assessment_mode'
    elif primary == 'safety_risk_thesis':
        level = 'hypothesis_level'
        draft_mode = 'safety_risk_assessment_mode'

    out = {
        'claim_strength_level': level,
        'supporting_basis': supporting,
        'limiting_basis': limiting,
        'structural_gaps': structural,
        'allowed_conclusion_scope': allowed,
        'disallowed_conclusion_scope': disallowed,
        'draft_mode': draft_mode
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
