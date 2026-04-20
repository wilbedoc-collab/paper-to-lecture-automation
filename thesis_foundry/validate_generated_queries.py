#!/usr/bin/env python3
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SHARED = ROOT.parent / 'router_orchestrator' / '02_shared'
if str(SHARED) not in sys.path:
    sys.path.insert(0, str(SHARED))

from query_contract_v1_2 import REQUIRED_BUCKETS
from query_contract_validator import validate_ranked_bucketed_query_contract

INPUT = ROOT / '01_intake' / 'ranked_query_payload.json'
OUTPUT = ROOT / '01_intake' / 'ranked_query_payload_validated.json'
MAX_PER_BUCKET = 5
BROAD_QUERY_BLOCKLIST = {
    'review',
    'overview',
    'general',
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def prune_bucket(items):
    kept = []
    for item in items:
        query = item.get('query', '').strip()
        lowered = query.lower()
        if any(token == lowered for token in BROAD_QUERY_BLOCKLIST):
            continue
        kept.append(item)
    kept = kept[:MAX_PER_BUCKET]
    for idx, item in enumerate(kept, start=1):
        item['rank'] = idx
    return kept


def main():
    payload = load_json(INPUT)
    validation = validate_ranked_bucketed_query_contract(payload)
    if not validation.valid:
        print('[validate_generated_queries_failed]', file=sys.stderr)
        for err in validation.errors:
            print(f'- {err}', file=sys.stderr)
        sys.exit(1)

    for bucket in REQUIRED_BUCKETS:
        payload[bucket] = prune_bucket(payload[bucket])

    validation = validate_ranked_bucketed_query_contract(payload)
    if not validation.valid:
        print('[validate_generated_queries_failed_after_prune]', file=sys.stderr)
        for err in validation.errors:
            print(f'- {err}', file=sys.stderr)
        sys.exit(1)

    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(OUTPUT)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
