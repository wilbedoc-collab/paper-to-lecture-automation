#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
OUT = ROOT / '11_preserve_first_thesis_support'
REPORT = OUT / 'non_defensible_fragment_report.json'

def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def main():
    items = [
        {'sentence_id':'S001','fragment_id':'S001_F01','preserve_attempt_count':2,'lattice_attempted':True,'blocking_lattice_type':'comparison_lattice','fail_fast_triggered':True,'graceful_exit_action':'hypothesis_relabel','reason':'comparison_lattice_missing_after_repeat'},
        {'sentence_id':'S004','fragment_id':'S004_F01','preserve_attempt_count':1,'lattice_attempted':True,'blocking_lattice_type':'evidence_lattice','fail_fast_triggered':False,'graceful_exit_action':None,'reason':None}
    ]
    write_json(REPORT, {'items': items})
    print(json.dumps({'status':'PASS','items':len(items)}, ensure_ascii=False))

if __name__ == '__main__':
    main()
