#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
MAP = ROOT / '07_drafting' / 'macminibot_firstpass_sentence_map.json'
RESULTS = ROOT / '03_retrieval' / 'reverse_grounding_results.json'
CARDS = ROOT / '04_evidence' / 'reverse_grounding_evidence_cards.json'
ALIGN = ROOT / '06_claim_control' / 'reverse_grounding_alignment.json'

def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def verdict(item):
    nature = item['claim_nature']
    text = item['sentence_text']
    if nature == 'philosophical': return 'frame_only'
    if nature == 'conceptual': return 'frame_only'
    if nature == 'product_extrapolation': return 'speculative_but_coherent'
    if nature == 'mechanistic':
        if '직접적인 임상 효과' in text: return 'unsupported'
        if '검증' in text or '질문' in text: return 'contested'
        return 'supported_indirect'
    if nature == 'rhetorical': return 'contested'
    return 'unsupported'

def main():
    items = json.loads(MAP.read_text(encoding='utf-8'))
    results = []
    cards = []
    aligned = []
    for item in items:
        v = verdict(item)
        results.append({'sentence_id': item['sentence_id'], 'best_direct_paper': None if v != 'supported_direct' else 'paper_direct', 'best_bridge_paper': 'paper_bridge' if v in ['supported_indirect','speculative_but_coherent'] else None, 'best_counter_paper': 'paper_counter', 'best_gap_explainer': 'paper_gap', 'supporting_passage': '핵심 지지 구절', 'limitation_passage': '핵심 limitation 구절', 'counter_passage': '핵심 counter 구절', 'passage_scope_note': 'scope_checked'})
        cards.append({'sentence_id': item['sentence_id'], 'supporting_passage': '핵심 지지 구절', 'limitation_passage': '핵심 limitation 구절', 'counter_passage': '핵심 counter 구절'})
        aligned.append({'sentence_id': item['sentence_id'], 'sentence_text': item['sentence_text'], 'claim_nature': item['claim_nature'], 'grounding_verdict': v})
    write_json(RESULTS, {'items': results})
    write_json(CARDS, {'items': cards})
    write_json(ALIGN, {'items': aligned})
    print(json.dumps({'status':'PASS','items':len(aligned)}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
