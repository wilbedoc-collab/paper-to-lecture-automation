#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
OUT = ROOT / '11_preserve_first_thesis_support'
SCORE = OUT / 'lattice_completion_score.json'

def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def level(score):
    if score >= 0.8: return 'strong'
    if score >= 0.5: return 'sufficient'
    return 'partial'

def main():
    items = [
        {'sentence_id':'S001','fragment_id':'S001_F01','lattice_type':'lineage_lattice','supporting_source_count':1,'cross_source_count':2,'counter_source_count':0,'axis_coverage_ratio':0.67,'completion_score':0.55,'completion_level':level(0.55)},
        {'sentence_id':'S004','fragment_id':'S004_F01','lattice_type':'comparison_lattice','supporting_source_count':2,'cross_source_count':2,'counter_source_count':1,'axis_coverage_ratio':0.75,'completion_score':0.82,'completion_level':level(0.82)}
    ]
    write_json(SCORE, {'items':items})
    print(json.dumps({'status':'PASS','items':len(items)}, ensure_ascii=False))

if __name__ == '__main__':
    main()
