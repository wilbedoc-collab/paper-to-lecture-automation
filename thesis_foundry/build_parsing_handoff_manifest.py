#!/usr/bin/env python3
import json
from datetime import datetime, timezone
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parent
PROMOTION_PATH = WORKSPACE / '03_retrieval' / 'fulltext_promotion_manifest.json'
SUMMARY_PATH = WORKSPACE / '03_retrieval' / 'claim_retrieval_summary.json'
OUTPUT_PATH = WORKSPACE / '03_harvest' / 'parsing_handoff_manifest.json'


def load_json(path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    promotion = load_json(PROMOTION_PATH, {'items': []})
    summary = load_json(SUMMARY_PATH, [])
    topic_id = 'unknown_topic'
    if summary:
        claim_text = (summary[0] or {}).get('claim_text') or 'unknown_topic'
        topic_id = str(claim_text)[:40]

    sources = []
    for idx, item in enumerate(promotion.get('items', []), start=1):
        if not item.get('handoff_allowed', False):
            continue
        local_path = WORKSPACE / '03_harvest' / 'mock_pdfs' / f"{item['source_id']}.pdf"
        sources.append({
            'source_id': item['source_id'],
            'paper_id': f"paper_{idx:03d}",
            'pmid_or_external_id': item['source_id'],
            'title': item['source_id'],
            'local_pdf_path_or_artifact_path': str(local_path),
            'originating_claim_id': item['claim_id'],
            'role_for_claim': 'mechanistic_support' if item['directness_guess'] == 'mechanistic' else 'translational_bridge',
            'originating_source_family': item['source_family'],
            'screening_decision': 'promote_fulltext',
            'reason_for_promotion': item['reason_for_promotion'],
            'retrieval_guardrail_note': item.get('guardrail_note', ''),
            'directness_guess': item['directness_guess'],
            'direction_guess': item['direction_guess'],
            'rank_within_claim': idx
        })

    manifest = {
        'topic_id': topic_id,
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'handoff_version': 'v1.1',
        'total_selected_sources': len(sources),
        'sources': sources
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'wrote {OUTPUT_PATH}')


if __name__ == '__main__':
    main()
