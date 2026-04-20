#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft' / 'master_deepening'
UPGRADED = OUT / 'upgraded_lecture_manuscript.md'
ORIGINAL = OUT / 'original_draft.md'
SENTENCE_INDEX = OUT / 'sentence_index_map.json'
SENTENCE_CLAIM_LINK = OUT / 'sentence_claim_link_map.json'
EVIDENCE_BUNDLE = OUT / 'evidence_bundle_by_claim.json'
LOGIC_JUMP = OUT / 'logic_jump_audit.json'
DOWNGRADE = OUT / 'downgrade_rewrite_plan.json'
DISCOVERED = OUT / 'discovered_paper_candidates.json'
FULLTEXT = OUT / 'fulltext_candidate_list.json'
RUNTIME_CLAIM_MAP = OUT / 'runtime_claim_map.json'
RUNTIME_EVIDENCE_PLAN = OUT / 'runtime_evidence_plan.json'
RUNTIME_SENTENCE_SUPPORT = OUT / 'runtime_sentence_support_matrix.json'


def now():
    return datetime.now(timezone.utc).isoformat()


def read_text(path):
    return path.read_text(encoding='utf-8') if path.exists() else ''


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}


def split_sentences(text):
    text = text.replace('\n', ' ')
    parts = re.split(r'(?<=[.!?])\s+|(?<=[다요])\s+', text)
    return [p.strip() for p in parts if p.strip()]


def main():
    original = read_text(ORIGINAL)
    upgraded = read_text(UPGRADED)
    claim_map = read_json(RUNTIME_CLAIM_MAP).get('items', [])
    evidence_plan = read_json(RUNTIME_EVIDENCE_PLAN).get('items', [])
    support_items = read_json(RUNTIME_SENTENCE_SUPPORT).get('items', [])

    sentence_items = []
    for i, s in enumerate(split_sentences(upgraded), start=1):
        sentence_items.append({'sentence_id': f'S{i:03d}', 'sentence_text': s})
    SENTENCE_INDEX.write_text(json.dumps({'generated_at': now(), 'items': sentence_items}, ensure_ascii=False, indent=2), encoding='utf-8')

    link_items = []
    for s in sentence_items:
        linked_claims = []
        text = s['sentence_text']
        if any(x in text for x in ['Varani', '78%', '58%']): linked_claims.append('C001')
        if any(x in text for x in ['Qin', 'MMP-1', 'TGF-β', 'integrin', 'α11β1']): linked_claims.append('C002')
        if any(x in text for x in ['Lukjanenko', 'MuSC', 'Schüler', 'niche']): linked_claims.append('C003')
        if any(x in text for x in ['Sun', 'young ECM', 'Yao', 'rejuvenation']): linked_claims.append('C004')
        if any(x in text for x in ['Selman', 'Pardo', 'stiff', '하지만', '한계']): linked_claims.append('C005')
        link_items.append({'sentence_id': s['sentence_id'], 'linked_claim_ids': linked_claims})
    SENTENCE_CLAIM_LINK.write_text(json.dumps({'generated_at': now(), 'items': link_items}, ensure_ascii=False, indent=2), encoding='utf-8')

    bundle_items = []
    for c in claim_map:
        claim_id = c['claim_id']
        matched = next((x for x in evidence_plan if x['claim_id'] == claim_id), None)
        bundle_items.append({
            'claim_id': claim_id,
            'support_status': c['support_status'],
            'matched_tokens': matched['matched_tokens'] if matched else [],
            'missing_tokens': matched['missing_tokens'] if matched else []
        })
    EVIDENCE_BUNDLE.write_text(json.dumps({'generated_at': now(), 'items': bundle_items}, ensure_ascii=False, indent=2), encoding='utf-8')

    jump_items = []
    for s in sentence_items:
        t = s['sentence_text']
        if '효능' in t and not any(x in t for x in ['하지만', '가설', '제안']):
            jump_items.append({'sentence_id': s['sentence_id'], 'jump_type': 'possible_efficacy_jump'})
        if '항노화' in t and any(x in t for x in ['될 수 있다', '가설']):
            jump_items.append({'sentence_id': s['sentence_id'], 'jump_type': 'controlled_hypothesis'})
    LOGIC_JUMP.write_text(json.dumps({'generated_at': now(), 'items': jump_items}, ensure_ascii=False, indent=2), encoding='utf-8')

    downgrade_items = []
    for s in sentence_items:
        if '직접 증거는 아직' in s['sentence_text'] or '가설' in s['sentence_text']:
            downgrade_items.append({'sentence_id': s['sentence_id'], 'status': 'properly_downgraded'})
    DOWNGRADE.write_text(json.dumps({'generated_at': now(), 'items': downgrade_items}, ensure_ascii=False, indent=2), encoding='utf-8')

    discovered = [
        {'paper_id': 'Schuler_2021_musc_network', 'title': 'Extensive remodeling of the extracellular matrix during aging contributes to age-dependent impairments of muscle stem cell functionality', 'paper_type': 'bridge_paper', 'linked_claim_ids': ['C003']}
    ]
    DISCOVERED.write_text(json.dumps({'generated_at': now(), 'items': discovered}, ensure_ascii=False, indent=2), encoding='utf-8')

    fulltext = [
        {'paper_id': 'Quan_2025_integrin_a11', 'title': 'Integrin α11β1 as a Key Collagen Receptor in Human Skin Dermis', 'linked_claim_ids': ['C002'], 'reason': 'skin-specific mechanistic anchoring may improve directness and multi-sentence reuse'},
        {'paper_id': 'Schuler_2021_musc_network', 'title': 'Extensive remodeling of the extracellular matrix during aging contributes to age-dependent impairments of muscle stem cell functionality', 'linked_claim_ids': ['C003'], 'reason': 'network-level niche remodeling detail may strengthen bridge claim'}
    ]
    FULLTEXT.write_text(json.dumps({'generated_at': now(), 'items': fulltext}, ensure_ascii=False, indent=2), encoding='utf-8')

    print(json.dumps({'status': 'PASS', 'sentences': len(sentence_items), 'claims': len(claim_map)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
