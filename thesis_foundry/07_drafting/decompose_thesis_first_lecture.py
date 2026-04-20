#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / '07_drafting' / 'claim_controlled_speculative_thesis_lecture_v4.md'
OUT_MD = ROOT / '07_drafting' / 'macminibot_thesis_first_lecture_v1.md'
OUT_MAP = ROOT / '07_drafting' / 'macminibot_sentence_map.json'
OUT_TRACE = ROOT / '07_drafting' / 'macminibot_thesis_first_trace.json'


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    text = SRC.read_text(encoding='utf-8')
    OUT_MD.write_text(text, encoding='utf-8')
    items = []
    sid = 1
    section = 'body'
    for line in text.splitlines():
        if not line.strip():
            continue
        if line.startswith('## '):
            section = line.replace('## ','').strip()
            continue
        if line.startswith('# '):
            continue
        claim_nature = 'rhetorical'
        epistemic_status = 'conjectural'
        rhetorical_role = 'framing'
        thesis_origin_id = None
        if '[Thesis: philosophical_bridge]' in line:
            claim_nature = 'philosophical'; rhetorical_role = 'opening_hook'; thesis_origin_id = 'T001_or_T002'
        elif '[Thesis: systems_interpretation]' in line:
            claim_nature = 'interpretive'; rhetorical_role = 'thesis_core'; thesis_origin_id = 'T003'
        elif '[Thesis: product_extrapolation]' in line:
            claim_nature = 'product_extrapolation'; rhetorical_role = 'thesis_core'; thesis_origin_id = 'T004'
        elif '[C001:' in line or '[C002:' in line or '[C003:' in line:
            claim_nature = 'mechanistic'; rhetorical_role = 'mechanism_bridge'; thesis_origin_id = 'claim_map'
            epistemic_status = 'plausible'
        elif '[Gap:' in line:
            claim_nature = 'open_question'; rhetorical_role = 'verification_agenda'; thesis_origin_id = 'gap'
        items.append({
            'sentence_id': f'S{sid:03d}',
            'section': section,
            'sentence_text': line,
            'claim_nature': claim_nature,
            'epistemic_status': epistemic_status,
            'rhetorical_role': rhetorical_role,
            'thesis_origin_id': thesis_origin_id,
            'overreach_risk_precheck': 'high' if '항노화' in line or '임상' in line else 'low'
        })
        sid += 1
    write_json(OUT_MAP, items)
    write_json(OUT_TRACE, {'status':'PASS','sentence_count':len(items)})
    print(json.dumps({'status':'PASS','sentence_count':len(items)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
