#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
PACK = ROOT / '03_retrieval' / 'expansion_axis_query_pack.json'
OUT = ROOT / '04_evidence' / 'expansion_axis_evidence_cards.json'

def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def paper_type(axis_type):
    if axis_type == 'frame_only': return 'conceptual_review'
    return 'mechanistic_review'

def main():
    items = json.loads(PACK.read_text(encoding='utf-8'))['items']
    out=[]
    for idx, item in enumerate(items, start=1):
        out.append({
            'axis_id': item['axis_id'],
            'best_support_paper': {'paper_id': f'P{idx:04d}', 'title': f'{item["axis_type"]} support paper', 'paper_type': paper_type(item['axis_type']), 'selected_passage': 'selected support passage', 'context_window_before': ['before sentence 1'], 'context_window_after': ['after sentence 1'], 'passage_role': 'review_synthesis', 'scope_note': 'context bounded'},
            'best_bridge_paper': {'paper_id': f'B{idx:04d}', 'title': f'{item["axis_type"]} bridge paper', 'paper_type': paper_type(item['axis_type']), 'selected_passage': 'selected bridge passage', 'context_window_before': ['before sentence 1'], 'context_window_after': ['after sentence 1'], 'passage_role': 'discussion', 'scope_note': 'context bounded'},
            'best_counter_paper': {'paper_id': f'C{idx:04d}', 'title': f'{item["axis_type"]} counter paper', 'paper_type': 'counter_review', 'selected_passage': 'selected counter passage', 'context_window_before': ['before sentence 1'], 'context_window_after': ['after sentence 1'], 'passage_role': 'counterevidence', 'scope_note': 'context bounded'},
            'best_gap_paper': {'paper_id': f'G{idx:04d}', 'title': f'{item["axis_type"]} gap paper', 'paper_type': 'gap_review', 'selected_passage': 'selected gap passage', 'context_window_before': ['before sentence 1'], 'context_window_after': ['after sentence 1'], 'passage_role': 'limitation', 'scope_note': 'context bounded'}
        })
    write_json(OUT, {'items': out})
    print(json.dumps({'status':'PASS','items':len(out)}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
