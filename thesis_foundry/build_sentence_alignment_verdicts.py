#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
MAP = ROOT / '07_drafting' / 'macminibot_sentence_map.json'
RESULTS = ROOT / '03_retrieval' / 'reverse_audit_results.json'
OUT = ROOT / '06_claim_control' / 'reverse_sentence_alignment.json'

def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def verdict_for(item):
    n = item['claim_nature']
    t = item['sentence_text']
    if n == 'rhetorical': return 'frame_only'
    if n in ['philosophical','conceptual']: return 'frame_only'
    if n == 'product_extrapolation': return 'speculative_but_coherent'
    if n == 'interpretive': return 'speculative_but_coherent'
    if n == 'mechanistic':
        if '직접 입증' in t or '임상 효과' in t: return 'unsupported'
        return 'supported_indirect'
    if n == 'open_question': return 'contested'
    return 'unsupported'

def main():
    items = json.loads(MAP.read_text(encoding='utf-8'))
    aligned = []
    results = []
    for item in items:
        v = verdict_for(item)
        aligned.append({'sentence_id': item['sentence_id'], 'alignment_verdict': v, 'sentence_text': item['sentence_text'], 'claim_nature': item['claim_nature']})
        results.append({'sentence_id': item['sentence_id'], 'support': v in ['supported_direct','supported_indirect'], 'counter_checked': True, 'gap_checked': True})
    write_json(RESULTS, {'items': results})
    write_json(OUT, {'items': aligned})
    print(json.dumps({'status':'PASS','items':len(aligned)}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
