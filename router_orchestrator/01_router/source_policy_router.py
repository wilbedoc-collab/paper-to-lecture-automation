#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / '03_jobs' / 'sample_job_specs' / 'sample_input.json'
OUTDIR = ROOT / '04_outputs' / 'normalized_job_specs'


def main():
    payload = json.loads(SAMPLE.read_text(encoding='utf-8')) if SAMPLE.exists() else {}
    source_policy = payload.get('source_policy', 'pubmed_only')
    out = {
        'source_policy': source_policy,
        'pubmed_enabled': source_policy != 'web_only',
        'web_enabled': source_policy in ['pubmed_plus_web', 'pubmed_plus_news', 'pubmed_plus_web_plus_market', 'web_only'],
        'market_enabled': source_policy == 'pubmed_plus_web_plus_market',
        'tier_separation_required': True
    }
    OUTDIR.mkdir(parents=True, exist_ok=True)
    outfile = OUTDIR / 'source_policy.json'
    outfile.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
