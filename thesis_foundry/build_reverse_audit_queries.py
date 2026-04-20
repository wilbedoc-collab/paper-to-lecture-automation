#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
MAP = ROOT / '07_drafting' / 'macminibot_sentence_map.json'
OUT = ROOT / '03_retrieval' / 'reverse_audit_query_pack.json'

def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def families(nature):
    if nature == 'empirical': return ['direct_support','indirect_support','counter','gap_confirmation']
    if nature == 'mechanistic': return ['indirect_support','counter','limitation','gap_confirmation']
    if nature == 'interpretive': return ['indirect_support','counter','gap_confirmation']
    if nature in ['conceptual','philosophical']: return ['frame_relevance','analogy','gap_confirmation']
    if nature == 'product_extrapolation': return ['design_rationale','mechanism','counter','gap_confirmation']
    if nature == 'rhetorical': return ['neighbor_dependency']
    return ['gap_confirmation']

def main():
    items = json.loads(MAP.read_text(encoding='utf-8'))
    pack = []
    for item in items:
        pack.append({'sentence_id': item['sentence_id'], 'sentence_text': item['sentence_text'], 'claim_nature': item['claim_nature'], 'query_families': families(item['claim_nature'])})
    write_json(OUT, {'items': pack})
    print(json.dumps({'status':'PASS','items':len(pack)}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
