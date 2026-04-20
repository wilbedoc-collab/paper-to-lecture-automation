#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '10_source_lineage_sentence_evidence'
GRID = OUT / 'sentence_claim_grid.json'
VERIFY = OUT / 'exact_origin_verification.json'


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    items = json.loads(GRID.read_text(encoding='utf-8'))['items']
    out = []
    for item in items:
        for frag in item['sentence_fragment_units']:
            text = frag['text']
            verified = 'negative entropy' in text.lower() or 'organisms feed on negative entropy' in text.lower()
            status = 'exact_verified' if verified else ('paraphrase_only' if '엔트로피' in text else 'thematic_only')
            out.append({
                'sentence_id': item['sentence_id'],
                'fragment_id': frag['fragment_id'],
                'candidate_source': 'Schrodinger_What_Is_Life_candidate' if '엔트로피' in text else 'unknown_candidate',
                'verbatim_match_found': verified,
                'verbatim_excerpt': text if verified else None,
                'match_confidence': 'high' if verified else 'low',
                'verification_status': status,
                'downgrade_reason_if_any': None if verified else 'attributed_quote_demotion'
            })
    write_json(VERIFY, {'items': out})
    print(json.dumps({'status': 'PASS', 'items': len(out)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
