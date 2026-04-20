#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '13_presentation_grade_original_draft'
STRUCTURE = OUT / 'original_lecture_structure_map.json'
CHUNKS = OUT / 'original_lecture_section_chunks.json'
STITCH = OUT / 'original_lecture_stitch_log.json'
INDEX = OUT / 'sentence_index_map_postdraft.json'
CITATION = OUT / 'citation_integrity_validation.json'
ADAPTIVE = OUT / 'adaptive_structure_gate_validation.json'
VALID = OUT / 'original_presentation_draft_validation.json'


def now():
    return datetime.now(timezone.utc).isoformat()


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    structure = load(STRUCTURE)
    chunks = load(CHUNKS)
    stitch = load(STITCH)
    index = load(INDEX)
    citation = load(CITATION)
    adaptive = load(ADAPTIVE)
    blocked_reasons = []

    if chunks.get('generation_mode') != 'section_by_section_only':
        blocked_reasons.append('single_pass_long_draft_generation_under_local_token_bound_setup')
    if not stitch.get('chunked_generation_used', False):
        blocked_reasons.append('chunked_generation_not_used')
    if index.get('sentence_count', 0) <= 0:
        blocked_reasons.append('postprocess_numbering_not_used')
    if citation.get('status') != 'PASS':
        if not citation.get('no_fabricated_citation_or_numeric_claim', False):
            blocked_reasons.append('fabricated_citation_or_fabricated_numeric_support')
        if not citation.get('citation_placeholders_logged_when_needed', False):
            blocked_reasons.append('unsupported_evidence_claim_without_placeholder')
    if adaptive.get('status') != 'PASS':
        blocked_reasons.append('adaptive_structure_used_without_gate_validation')

    status = 'BLOCKED' if blocked_reasons else 'PASS'
    write_json(VALID, {
        'generated_at': now(),
        'status': status,
        'checks': {
            'chunked_generation_used': stitch.get('chunked_generation_used', False),
            'postprocess_numbering_used': index.get('sentence_count', 0) > 0,
            'no_fabricated_citation_or_numeric_claim': citation.get('no_fabricated_citation_or_numeric_claim', False),
            'citation_placeholders_logged_when_needed': citation.get('citation_placeholders_logged_when_needed', False),
            'adaptive_structure_gate_passed_if_used': adaptive.get('status') == 'PASS',
        },
        'blocked_reasons': blocked_reasons,
        'local_output_token_cap_range': structure.get('local_output_token_cap_range'),
        'section_adequacy_min': structure.get('section_adequacy_min'),
        'section_adequacy': [
            {
                'chunk_id': item.get('chunk_id'),
                'actual_token_estimate': item.get('actual_token_estimate'),
                'section_adequacy': item.get('section_adequacy', 'unknown')
            }
            for item in chunks.get('items', [])
        ],
    })
    print(json.dumps({'status': status, 'blocked_reasons': blocked_reasons}, ensure_ascii=False))


if __name__ == '__main__':
    main()
