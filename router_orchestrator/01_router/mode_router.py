#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTDIR = ROOT / '04_outputs' / 'router_decisions'
SAMPLE = ROOT / '03_jobs' / 'sample_job_specs' / 'sample_input.json'


def route(text: str):
    low = text.lower()
    if any(x in low for x in ['trend', '경향', '트렌드', 'field', 'map', '흐름']):
        return {
            'input_text': text,
            'detected_mode': 'exploration_mode',
            'confidence': 0.92,
            'reason': [
                'The request asks for research trends and literature landscape.',
                'No explicit thesis requiring defense is present.',
                'Exploration output is more appropriate than advocacy output.'
            ],
            'secondary_mode_candidates': ['broad_review_mode'],
            'recommended_engine': 'exploration_mapper',
            'needs_clarification': False
        }
    if any(x in low for x in ['더 유리', 'defend', '방어', 'thesis', 'claim']):
        return {
            'input_text': text,
            'detected_mode': 'thesis_mode',
            'confidence': 0.9,
            'reason': ['The request contains a defendable thesis or claim.'],
            'secondary_mode_candidates': ['broad_review_mode'],
            'recommended_engine': 'deep_thesis_builder',
            'needs_clarification': False
        }
    return {
        'input_text': text,
        'detected_mode': 'broad_review_mode',
        'confidence': 0.7,
        'reason': ['The request appears broad and educational rather than exploratory or thesis-defensive.'],
        'secondary_mode_candidates': [],
        'recommended_engine': 'broad_review_builder',
        'needs_clarification': False
    }


def main():
    payload = json.loads(SAMPLE.read_text(encoding='utf-8')) if SAMPLE.exists() else {'input_text': ''}
    out = route(payload.get('input_text', ''))
    OUTDIR.mkdir(parents=True, exist_ok=True)
    outfile = OUTDIR / 'router_decision.json'
    outfile.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
