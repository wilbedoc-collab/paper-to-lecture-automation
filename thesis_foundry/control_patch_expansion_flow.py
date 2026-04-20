#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
OUT = ROOT / '11_preserve_first_thesis_support'
BUDGET = OUT / 'patch_flow_budget.json'

def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def main():
    items = [
        {'sentence_id':'S001','original_word_count':8,'max_patch_word_count':26,'max_inline_lattice_count':2,'overflow_detected':False,'overflow_resolution':None},
        {'sentence_id':'S004','original_word_count':13,'max_patch_word_count':31,'max_inline_lattice_count':2,'overflow_detected':True,'overflow_resolution':'move_lattice_to_support_note'}
    ]
    write_json(BUDGET, {'items':items})
    print(json.dumps({'status':'PASS','items':len(items)}, ensure_ascii=False))

if __name__ == '__main__':
    main()
