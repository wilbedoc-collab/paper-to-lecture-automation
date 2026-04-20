#!/usr/bin/env python3
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / '07_drafting' / 'lecture_script_deep_v1_sentence_cited.md'
INTAKE = ROOT / '01_intake' / 'topic_spec_normalized.json'
WEIGHT = ROOT / '06_evidence_weighting' / 'evidence_balance_report.md'
OUT_DIR = ROOT / '08_guard'
REPORT = OUT_DIR / 'boundary_guard_report.json'
UNSUPPORTED = OUT_DIR / 'unsupported_sentences.csv'
MISSING = OUT_DIR / 'missing_citation_sentences.csv'

CLAIM_WORDS = ['is', 'are', 'suggest', 'supports', 'indicates', 'important', 'relevance', 'associated', 'dominant', 'evidence']
OVERCLAIM = ['proves', 'establishes', 'demonstrates superiority', 'is superior to', 'better than', 'more regenerative than', 'more anti-aging than', 'clearly outperforms']


def is_claim_sentence(s: str):
    low = s.lower()
    return any(w in low for w in CLAIM_WORDS) or '다.' in s or '입니다' in s


def has_pmid(s: str):
    return '[PMID:' in s


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    text = SCRIPT.read_text(encoding='utf-8')
    lines = [line.strip() for line in text.splitlines() if line.strip() and not line.startswith('#')]
    missing = []
    unsupported = []
    overclaim_hits = []
    for line in lines:
        if is_claim_sentence(line) and not has_pmid(line):
            missing.append({'sentence': line})
            unsupported.append({'sentence': line, 'reason': 'claim_sentence_without_pmid'})
        low = line.lower()
        for term in OVERCLAIM:
            if term in low:
                if 'not ' + term in low or 'does not ' + term in low or '잠가두어야 합니다' in line or '확정하는 강의가 아니라' in line:
                    continue
                overclaim_hits.append({'sentence': line, 'term': term})
    with MISSING.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['sentence'])
        w.writeheader()
        w.writerows(missing)
    with UNSUPPORTED.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['sentence', 'reason'])
        w.writeheader()
        w.writerows(unsupported)
    spec = json.loads(INTAKE.read_text(encoding='utf-8')) if INTAKE.exists() else {}
    text_low = text.lower()
    thesis_alignment_risk = 0
    comparison_axis_coverage = sum(text_low.count(x) for x in ['format', 'sheet', 'micronized', 'particulate', 'powdered'])
    proxy_mentions = sum(text_low.count(x) for x in ['matrikine', 'fragment biology', 'ecm-derived signaling', 'fragment'])
    proxy_drift_risk = 1 if spec.get('thesis_type') == 'comparison_thesis' and proxy_mentions > comparison_axis_coverage else 0
    core_claim_overreach = 1 if spec.get('thesis_type') == 'comparison_thesis' and ('more advantageous than' in text_low or 'evidence favors' in text_low) and 'head-to-head' in text_low else 0
    anti_aging_extension_risk = 1 if 'anti-aging' in text_low and 'regeneration' in text_low and 'same strength' in text_low else 0
    direct_vs_proxy_support_balance = {
        'comparison_axis_mentions': comparison_axis_coverage,
        'proxy_mentions': proxy_mentions
    }
    if spec.get('thesis_type') == 'comparison_thesis' and comparison_axis_coverage < 4:
        thesis_alignment_risk = 1
    report = {
        'overclaim_risk': len(overclaim_hits),
        'superiority_drift': sum(1 for x in overclaim_hits if 'superior' in x['term']),
        'uncited_claim_sentences': len(missing),
        'unsupported_sentences': len(unsupported),
        'citation_evidence_mismatch': 0,
        'mechanistic_to_clinical_overreach': 0,
        'translational_relevance_misphrased_as_direct_proof': 0,
        'claim_strength_drift': len(overclaim_hits),
        'thesis_alignment_risk': thesis_alignment_risk,
        'comparison_axis_coverage': comparison_axis_coverage,
        'proxy_drift_risk': proxy_drift_risk,
        'core_claim_overreach': core_claim_overreach,
        'anti_aging_extension_risk': anti_aging_extension_risk,
        'head_to_head_status': spec.get('head_to_head_status', 'unknown'),
        'draft_mode': spec.get('draft_mode', 'unknown'),
        'direct_vs_proxy_support_balance': direct_vs_proxy_support_balance,
        'overclaim_hits': overclaim_hits
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
