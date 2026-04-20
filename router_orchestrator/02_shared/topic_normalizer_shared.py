#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / '03_jobs' / 'sample_job_specs' / 'sample_input.json'
OUT = ROOT / '04_outputs' / 'normalized_job_specs' / 'topic_normalized.json'


def normalize(text: str):
    clean = re.sub(r'\s+', ' ', text).strip()
    return {
        'original_input': text,
        'normalized_text': clean,
        'language_guess': 'ko' if re.search(r'[가-힣]', text) else 'en'
    }


def main():
    payload = json.loads(SAMPLE.read_text(encoding='utf-8')) if SAMPLE.exists() else {'input_text': ''}
    out = normalize(payload.get('input_text', ''))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
