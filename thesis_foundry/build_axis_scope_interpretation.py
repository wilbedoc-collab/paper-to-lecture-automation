#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
AXES = ROOT / '07_drafting' / 'source_sentence_expansion_map.json'
OUT = ROOT / '07_drafting' / 'axis_context_interpretation.json'

def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def verdict(axis_type):
    if axis_type == 'frame_only': return ('conceptual_only','matrix_interface','medium','frame_expansion','mechanistic phrasing','frame_only')
    if axis_type in ['structural_cue','mechanical_cue','biochemical_cue','receptor_sensor','cellular_response','tissue_response']:
        return ('mechanistic_only','cellular','medium','mechanism_expansion','clinical efficacy','expandable_indirect')
    return ('review_level','matrix_interface','low','limitation_expansion','direct efficacy','contested')

def main():
    items = json.loads(AXES.read_text(encoding='utf-8'))['items']
    out=[]
    for item in items:
        for axis in item['axes']:
            es, bl, cb, allow, forbid, v = verdict(axis['axis_type'])
            out.append({'axis_id': axis['axis_id'], 'evidence_scope': es, 'biological_level': bl, 'confidence_band': cb, 'allowed_extension_surface': allow, 'forbidden_extension_surface': forbid, 'axis_verdict': v})
    write_json(OUT, {'items': out})
    print(json.dumps({'status':'PASS','items':len(out)}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
