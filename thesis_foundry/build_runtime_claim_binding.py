#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft' / 'master_deepening'
MERGED = OUT / 'preserve_first_merged_seed.md'
CLAIM_MAP = OUT / 'runtime_claim_map.json'
EVIDENCE_PLAN = OUT / 'runtime_evidence_plan.json'

CLAIMS = [
    ('C001', '세포-ECM 접촉 감소는 피부 노화의 직접 관찰 가능한 현상이다.'),
    ('C002', '접촉 감소는 mechanotransduction 붕괴와 MMP-1 악순환으로 연결된다.'),
    ('C003', '이 프레임은 줄기세포 niche 노화에도 확장된다.'),
    ('C004', 'young ECM cue는 늙은 세포 상태의 일부를 되돌릴 수 있다.'),
    ('C005', '접촉 증가가 항상 좋은 것은 아니며 stiffness와 병적 고착을 구분해야 한다.')
]

PAPER_RULES = {
    'C001': ['Varani', '78%', '58%'],
    'C002': ['Qin', 'MMP-1', 'TGF-β'],
    'C003': ['Lukjanenko', 'MuSC', 'Schüler'],
    'C004': ['Sun', 'young ECM', 'Yao'],
    'C005': ['Selman', 'Pardo', 'stiff']
}


def now():
    return datetime.now(timezone.utc).isoformat()


def read_text(path):
    return path.read_text(encoding='utf-8') if path.exists() else ''


def main():
    text = read_text(MERGED)
    claim_items = []
    evidence_items = []
    for cid, claim_text in CLAIMS:
        hits = [token for token in PAPER_RULES[cid] if re.search(re.escape(token), text, re.IGNORECASE)]
        claim_items.append({
            'claim_id': cid,
            'claim_text': claim_text,
            'evidence_hits': hits,
            'support_status': 'strong' if len(hits) >= 3 else ('moderate' if len(hits) == 2 else 'weak')
        })
        evidence_items.append({
            'claim_id': cid,
            'required_paper_tokens': PAPER_RULES[cid],
            'matched_tokens': hits,
            'missing_tokens': [x for x in PAPER_RULES[cid] if x not in hits]
        })
    CLAIM_MAP.write_text(json.dumps({'generated_at': now(), 'items': claim_items}, ensure_ascii=False, indent=2), encoding='utf-8')
    EVIDENCE_PLAN.write_text(json.dumps({'generated_at': now(), 'items': evidence_items}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'status': 'PASS', 'claims': len(claim_items)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
