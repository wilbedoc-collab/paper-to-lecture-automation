#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft' / 'master_deepening'
MERGED = OUT / 'preserve_first_merged_seed.md'
UPGRADED = OUT / 'upgraded_lecture_manuscript.md'
REPORT = OUT / 'claim_support_gain_evaluation.json'

CLAIMS = {
    'aging_as_contact_collapse': {
        'claim_patterns': [r'노화는.*접촉', r'collapse of the living interface|접촉 붕괴'],
        'support_patterns': [r'Varani|78%|58%', r'Qin|MMP-1', r'α11β1|integrin α11']
    },
    'mechanotransduction_is_core': {
        'claim_patterns': [r'mechanotransduction|기계신호', r'integrin|focal adhesion'],
        'support_patterns': [r'YAP/TAZ|FAK|RhoA/ROCK', r'TGF-β|Smad', r'Science Advances 2020|Shin']
    },
    'niche_contact_decline_extends_beyond_skin': {
        'claim_patterns': [r'niche', r'줄기세포'],
        'support_patterns': [r'Lukjanenko|fibronectin', r'Cell Reports|MuSC|Schüler', r'Brunet|Rando|Goodell']
    },
    'young_ecm_can_partially_rejuvenate': {
        'claim_patterns': [r'young ECM|젊은 ECM', r'rejuvenat|기능 회복'],
        'support_patterns': [r'Sun', r'Lynch|Pei', r'Nature Materials|soft matrix|Yao']
    },
    'not_all_contact_gain_is_good': {
        'claim_patterns': [r'항상 좋은 것은 아니다|단순히 .*좋다.*아니다', r'stiff|섬유화'],
        'support_patterns': [r'Selman|Pardo', r'hyperadhesive|focal adhesion', r'YAP/TAZ|mechanotransduction']
    }
}

NEW_KEY_PAPERS = [
    'Varani', 'Qin', 'integrin α11', 'Lukjanenko', 'Schüler', 'Brunet', 'Sun', 'Lynch', 'Pei', 'Yao', 'Selman', 'Pardo'
]


def now():
    return datetime.now(timezone.utc).isoformat()


def read_text(path):
    return path.read_text(encoding='utf-8') if path.exists() else ''


def count_support(text, patterns):
    return sum(1 for p in patterns if re.search(p, text, re.IGNORECASE))


def evaluate_claims(text):
    result = {}
    for name, spec in CLAIMS.items():
        claim_present = all(re.search(p, text, re.IGNORECASE) for p in spec['claim_patterns'])
        support_hits = count_support(text, spec['support_patterns'])
        if not claim_present:
            grade = 'absent'
        elif support_hits >= 3:
            grade = 'strong'
        elif support_hits == 2:
            grade = 'moderate'
        elif support_hits == 1:
            grade = 'weak'
        else:
            grade = 'unsupported'
        result[name] = {
            'claim_present': claim_present,
            'support_hits': support_hits,
            'grade': grade,
        }
    return result


def grade_score(label):
    return {'absent':0,'unsupported':1,'weak':2,'moderate':3,'strong':4}[label]


def paper_set(text):
    found = []
    for paper in NEW_KEY_PAPERS:
        if re.search(re.escape(paper), text, re.IGNORECASE):
            found.append(paper)
    return sorted(set(found))


def main():
    seed = read_text(MERGED)
    upgraded = read_text(UPGRADED)
    seed_claims = evaluate_claims(seed)
    upgraded_claims = evaluate_claims(upgraded)

    claim_upgrades = {}
    total_gain = 0
    for name in CLAIMS:
        before = seed_claims[name]['grade']
        after = upgraded_claims[name]['grade']
        gain = grade_score(after) - grade_score(before)
        total_gain += gain
        claim_upgrades[name] = {
            'before': before,
            'after': after,
            'gain': gain
        }

    seed_papers = paper_set(seed)
    upgraded_papers = paper_set(upgraded)
    new_papers_added = sorted(set(upgraded_papers) - set(seed_papers))

    result = {
        'generated_at': now(),
        'seed_claims': seed_claims,
        'upgraded_claims': upgraded_claims,
        'claim_upgrades': claim_upgrades,
        'total_claim_support_gain': total_gain,
        'seed_key_papers': seed_papers,
        'upgraded_key_papers': upgraded_papers,
        'new_key_papers_added': new_papers_added,
        'new_key_paper_gain': len(new_papers_added),
    }
    result['verdict'] = 'CLAIM_SUPPORT_GAIN_CONFIRMED' if total_gain > 0 or len(new_papers_added) > 0 else 'NO_CLAIM_SUPPORT_GAIN_PROVEN'
    REPORT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'verdict': result['verdict'], 'total_claim_support_gain': total_gain, 'new_key_paper_gain': len(new_papers_added)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
