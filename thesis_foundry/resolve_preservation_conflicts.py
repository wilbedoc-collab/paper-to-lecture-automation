#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
OUT = ROOT / '11_preserve_first_thesis_support'
RES = OUT / 'preservation_conflict_resolution.json'

def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def main():
    items = [
        {'sentence_id':'S001','fragment_id':'S001_F01','protected_term':'가장','conflict_type':'ranking_term_conflict','preservation_priority':'meaning_axis','downgrade_pressure':'high','chosen_resolution':'preserve_term_attach_limiter','reason':'ranking strength reduced by limiter'},
        {'sentence_id':'S004','fragment_id':'S004_F01','protected_term':'모든','conflict_type':'universality_term_conflict','preservation_priority':'contrast_structure','downgrade_pressure':'high','chosen_resolution':'last_resort_term_relaxation','reason':'universality caused unsupported totalization'}
    ]
    write_json(RES, {'items':items})
    print(json.dumps({'status':'PASS','items':len(items)}, ensure_ascii=False))

if __name__ == '__main__':
    main()
