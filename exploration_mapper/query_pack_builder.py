#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INFILE = ROOT / '00_input' / 'input_payload_template.json'
OUTDIR = ROOT / '02_queries'


def main():
    payload = json.loads(INFILE.read_text(encoding='utf-8'))
    topic = payload.get('topic') or payload.get('question') or ''
    broad = [topic, f"{topic} review", f"{topic} trend"]
    narrow = [f"{topic} mechanism", f"{topic} clinical", f"{topic} translational"]
    literature = {'broad_queries': broad, 'narrow_queries': narrow}
    web = {'broad_queries': broad, 'narrow_queries': [f"{topic} company", f"{topic} news", f"{topic} patent"]}
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / 'literature_query_pack.json').write_text(json.dumps(literature, ensure_ascii=False, indent=2), encoding='utf-8')
    (OUTDIR / 'web_query_pack.json').write_text(json.dumps(web, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'literature': literature, 'web': web}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
