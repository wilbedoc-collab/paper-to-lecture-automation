#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / '00_specs' / 'output_contract_registry.yaml'
OUT = ROOT / '04_outputs' / 'normalized_job_specs' / 'output_contract_registry.json'


def parse_yaml_like(text: str):
    return {'raw_text': text}


def main():
    text = REG.read_text(encoding='utf-8')
    out = parse_yaml_like(text)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(OUT)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
