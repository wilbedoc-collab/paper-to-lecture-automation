import json
from pathlib import Path
from datetime import datetime

WORKSPACE = Path(__file__).resolve().parent
EVIDENCE_DIR = WORKSPACE / '04_evidence'
CARDS_PATH = EVIDENCE_DIR / 'evidence_cards.json'
SUMMARY_PATH = EVIDENCE_DIR / 'evidence_cards_summary.json'


def build_card(record: dict, idx: int) -> dict:
    return {
        'evidence_id': f'evidence_{idx:03d}',
        'source_id': record.get('source_id'),
        'originating_claim_id': record.get('originating_claim_id'),
        'originating_source_family': record.get('originating_source_family'),
        'directness_guess': record.get('directness_guess'),
        'direction_guess': record.get('direction_guess'),
        'retrieval_guardrail_note': record.get('retrieval_guardrail_note'),
        'paper_id': record.get('paper_id'),
        'pmid': record.get('pmid_or_external_id'),
        'title': record.get('title'),
        'artifact_md_path': record.get('local_pdf_path_or_artifact_path')
    }


def main(parser_manifest_path: str):
    parser_manifest = json.loads(Path(parser_manifest_path).read_text(encoding='utf-8'))
    cards = [build_card(item, idx) for idx, item in enumerate(parser_manifest.get('sources', []), start=1)]
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    CARDS_PATH.write_text(json.dumps(cards, ensure_ascii=False, indent=2), encoding='utf-8')
    summary = {'generated_at': datetime.now().isoformat(), 'card_count': len(cards), 'output': str(CARDS_PATH)}
    SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'wrote {CARDS_PATH}')
    print(f'cards={len(cards)}')


if __name__ == '__main__':
    import sys
    if len(sys.argv) != 2:
        raise SystemExit('usage: build_evidence_cards.py <parser_output_manifest.json>')
    main(sys.argv[1])
