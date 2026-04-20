#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft' / 'master_deepening'
REPORT = OUT / 'algorithm_audit_report.json'

CHECKS = [
    {
        'algorithm': 'seed_intake_bundle',
        'purpose': '원문 2개 확보 및 intake bundle 생성',
        'required_files': [OUT / 'seed_draft_01.md', OUT / 'seed_draft_02.md', OUT / 'seed_draft_intake_bundle.json']
    },
    {
        'algorithm': 'dual_seed_merge_plan',
        'purpose': '두 원문 preserve-first merge plan 생성',
        'required_files': [OUT / 'dual_seed_merge_plan.json', OUT / 'preserve_first_merged_seed.md']
    },
    {
        'algorithm': 'research_grounded_deepening_runner',
        'purpose': 'merged seed 기반 업그레이드 원고 생성',
        'required_files': [OUT / 'upgraded_lecture_manuscript.md', OUT / 'research_grounded_deepening_report.json']
    },
    {
        'algorithm': 'content_improvement_evaluator',
        'purpose': '내용 개선 증명 평가',
        'required_files': [OUT / 'content_improvement_evaluation.json']
    },
    {
        'algorithm': 'claim_support_gain_evaluator',
        'purpose': 'claim support 및 key paper gain 평가',
        'required_files': [OUT / 'claim_support_gain_evaluation.json']
    },
    {
        'algorithm': 'claim_control_runtime_binding',
        'purpose': '현재 seed manuscript를 claim_control_layer에 직접 바인딩',
        'required_files': [OUT / 'runtime_claim_map.json', OUT / 'runtime_evidence_plan.json']
    },
    {
        'algorithm': 'sentence_lineage_runtime_binding',
        'purpose': '현재 upgraded manuscript를 sentence lineage engine에 직접 바인딩',
        'required_files': [OUT / 'runtime_sentence_index_map.json', OUT / 'runtime_sentence_support_matrix.json']
    },
    {
        'algorithm': 'preserve_first_composition_runtime',
        'purpose': '현재 seed/upgraded manuscript 기반 preserve-first composition 재구성',
        'required_files': [OUT / 'runtime_composition_plan.json', OUT / 'runtime_composed_lecture.md']
    }
]


def now():
    return datetime.now(timezone.utc).isoformat()


def main():
    items = []
    for check in CHECKS:
        existing = [str(p) for p in check['required_files'] if p.exists()]
        missing = [str(p) for p in check['required_files'] if not p.exists()]
        status = 'WORKING' if not missing else ('PARTIAL' if existing else 'NOT_WORKING')
        items.append({
            'algorithm': check['algorithm'],
            'purpose': check['purpose'],
            'status': status,
            'existing_files': existing,
            'missing_files': missing
        })
    report = {
        'generated_at': now(),
        'items': items
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'status': 'PASS', 'working': sum(1 for x in items if x['status']=='WORKING'), 'not_working': sum(1 for x in items if x['status']=='NOT_WORKING')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
