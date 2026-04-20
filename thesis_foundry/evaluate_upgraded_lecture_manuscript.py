#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft' / 'master_deepening'
SEED1 = OUT / 'seed_draft_01.md'
SEED2 = OUT / 'seed_draft_02.md'
MERGED = OUT / 'preserve_first_merged_seed.md'
UPGRADED = OUT / 'upgraded_lecture_manuscript.md'
REPORT = OUT / 'content_improvement_evaluation.json'

KEY_EVIDENCE_PATTERNS = {
    'Varani_direct_contact': [r'78%', r'58%', r'Varani'],
    'Qin_collapse_loop': [r'Qin', r'MMP-1', r'fragmentation'],
    'Integrin_a11_axis': [r'α11β1', r'integrin α11', r'2025년 JID'],
    'Lukjanenko_fibronectin_niche': [r'Lukjanenko', r'fibronectin', r'skeletal muscle'],
    'Schuler_niche_remodeling': [r'Cell Reports', r'MuSC', r'niche remodeling'],
    'Young_ECM_rejuvenation': [r'young ECM', r'rejuvenat', r'MSC'],
    'Stiffness_caveat': [r'stiff', r'crosslink', r'Selman', r'Pardo'],
    'Hallmark_limit': [r'hallmarks', r'직접 증거', r'포유류'],
}

LOGIC_AXIS_PATTERNS = {
    'direct_observation': [r'직접', r'관찰', r'사람 피부'],
    'mechanism': [r'mechanotransduction', r'integrin', r'focal adhesion', r'YAP/TAZ', r'TGF-β'],
    'collapse_loop': [r'악순환', r'self-reinforcing', r'collapse loop'],
    'niche_extension': [r'niche', r'줄기세포', r'MuSC', r'fibronectin'],
    'rejuvenation': [r'rejuvenat', r'young ECM', r'기능 회복'],
    'caveat_or_limit': [r'하지만', r'한계', r'과장', r'직접 증거는 아직'],
    'clinical_translation': [r'임상', r'재생의학', r'therapeutic', r'치료'],
}


def now():
    return datetime.now(timezone.utc).isoformat()


def read_text(path):
    return path.read_text(encoding='utf-8') if path.exists() else ''


def match_score(text, patterns):
    hits = 0
    matched = []
    for name, regs in patterns.items():
        ok = all(re.search(reg, text, re.IGNORECASE) for reg in regs)
        if ok:
            hits += 1
            matched.append(name)
    return hits, matched


def axis_presence(text, patterns):
    out = {}
    for name, regs in patterns.items():
        out[name] = any(re.search(reg, text, re.IGNORECASE) for reg in regs)
    return out


def paragraph_count(text):
    return len([p for p in text.split('\n\n') if p.strip()])


def compare(seed_text, upgraded_text):
    seed_evidence_score, seed_evidence_hits = match_score(seed_text, KEY_EVIDENCE_PATTERNS)
    upgraded_evidence_score, upgraded_evidence_hits = match_score(upgraded_text, KEY_EVIDENCE_PATTERNS)

    seed_axes = axis_presence(seed_text, LOGIC_AXIS_PATTERNS)
    upgraded_axes = axis_presence(upgraded_text, LOGIC_AXIS_PATTERNS)

    gained_axes = [k for k in upgraded_axes if upgraded_axes[k] and not seed_axes[k]]
    retained_axes = [k for k in upgraded_axes if upgraded_axes[k] and seed_axes[k]]

    return {
        'seed_word_count': len(seed_text.split()),
        'upgraded_word_count': len(upgraded_text.split()),
        'seed_paragraph_count': paragraph_count(seed_text),
        'upgraded_paragraph_count': paragraph_count(upgraded_text),
        'key_evidence_score_before': seed_evidence_score,
        'key_evidence_score_after': upgraded_evidence_score,
        'key_evidence_gain': upgraded_evidence_score - seed_evidence_score,
        'key_evidence_hits_before': seed_evidence_hits,
        'key_evidence_hits_after': upgraded_evidence_hits,
        'logic_axes_before': seed_axes,
        'logic_axes_after': upgraded_axes,
        'logic_axes_gained': gained_axes,
        'logic_axes_retained': retained_axes,
    }


def main():
    seed_text = read_text(MERGED)
    upgraded_text = read_text(UPGRADED)
    result = compare(seed_text, upgraded_text)
    result['generated_at'] = now()
    result['verdict'] = 'CONTENT_GAIN_CONFIRMED' if (result['key_evidence_gain'] > 0 or result['logic_axes_gained']) else 'NO_CONTENT_GAIN_PROVEN'
    REPORT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'verdict': result['verdict'], 'key_evidence_gain': result['key_evidence_gain'], 'logic_axes_gained': result['logic_axes_gained']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
