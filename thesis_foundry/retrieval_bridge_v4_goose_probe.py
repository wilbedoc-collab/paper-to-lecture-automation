#!/usr/bin/env python3
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '03_retrieval' / 'goose_probe_report.json'


def now():
    return datetime.now(timezone.utc).isoformat()


def should_use_goose_helper(title: str, abstract: str):
    text = f"{title}\n{abstract}".strip()
    token_est = len(text.split())
    sentence_est = sum(text.count(x) for x in '.!?')
    long_enough = token_est >= 120
    ambiguous = any(token in text.lower() for token in ['ambiguous', 'unclear', 'mixed findings', 'requires full text'])
    dense = sentence_est >= 4
    return long_enough or (ambiguous and dense)


def goose_like_helper_output(title: str, abstract: str):
    sentences = [s.strip() for s in abstract.replace('\n', ' ').split('. ') if s.strip()]
    selected = sentences[:2] if len(sentences) >= 2 else sentences[:1]
    return {
        'key_sentence_candidates': selected,
        'compression_candidate': ' '.join(selected)[:280]
    }


def deterministic_validator(helper_output, abstract: str):
    abstract_norm = abstract.replace('\n', ' ')
    accepted = []
    for sent in helper_output['key_sentence_candidates']:
        if sent and sent in abstract_norm:
            accepted.append(sent)
    compression = helper_output['compression_candidate']
    accepted_compression = compression if compression and compression in abstract_norm else None
    return {
        'accepted_sentences': accepted,
        'accepted_compression': accepted_compression,
        'accepted': bool(accepted or accepted_compression)
    }


def main():
    cases = [
        {
            'case_id': 'probe_001',
            'title': 'Ambiguous translational ECM-contact study',
            'abstract': 'This translational study explored ECM-contact restoration across aging tissue contexts. Results were mixed and require full text inspection for directness clarification. Several mechanistic observations were noted. Human relevance remained uncertain but plausible.'
        },
        {
            'case_id': 'probe_002',
            'title': 'Short clear mechanistic abstract',
            'abstract': 'Fibroblast adhesion influenced signaling.'
        }
    ]
    results = []
    for case in cases:
        invoke = should_use_goose_helper(case['title'], case['abstract'])
        helper = goose_like_helper_output(case['title'], case['abstract']) if invoke else None
        validated = deterministic_validator(helper, case['abstract']) if helper else {'accepted': False, 'accepted_sentences': [], 'accepted_compression': None}
        results.append({
            'case_id': case['case_id'],
            'goose_helper_invoked': invoke,
            'helper_output': helper,
            'validator_result': validated,
            'safe_to_integrate': invoke and validated['accepted']
        })
    report = {
        'generated_at': now(),
        'retrieval_bridge_v4_current_goose_integration': False,
        'probe_cases': results,
        'recommendation': 'integrate helper-only Goose path into retrieval_bridge_v4 if and only if validator-accepted candidates exist' if any(r['safe_to_integrate'] for r in results) else 'remove nominal Goose mention from retrieval bridge docs/path'
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
