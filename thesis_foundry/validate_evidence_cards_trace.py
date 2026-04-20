#!/usr/bin/env python3
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CARDS = ROOT / '04_evidence' / 'evidence_cards.json'
REPORT = ROOT / '04_evidence' / 'evidence_cards_trace_validation_report.json'

REQUIRED = ['source_id', 'originating_claim_id', 'originating_source_family', 'directness_guess', 'direction_guess', 'retrieval_guardrail_note']


def load_json(path, default=None):
    if not Path(path).exists():
        return default
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def now():
    return datetime.now(timezone.utc).isoformat()


def main():
    cards = load_json(CARDS, [])
    missing = []
    for card in cards:
        for field in REQUIRED:
            if field not in card:
                missing.append({'evidence_id': card.get('evidence_id'), 'missing_field': field})
    report = {
        'validated_at': now(),
        'card_count': len(cards),
        'status': 'PASS' if not missing else 'BLOCKED',
        'missing_trace_fields': missing
    }
    write_json(REPORT, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
