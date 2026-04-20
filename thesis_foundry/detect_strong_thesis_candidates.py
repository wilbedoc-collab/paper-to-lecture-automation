#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
LECTURE = ROOT / '07_drafting' / 'macminibot_firstpass_lecture_v1.md'
OUT = ROOT / '11_preserve_first_thesis_support'
MAP = OUT / 'strong_thesis_candidate_map.json'

def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def classify(text):
    score = 0
    triggers=[]
    for term,tt in [('가장','ranking_superiority'),('이상적','therapeutic_implication'),('극대화','hybrid_high_risk'),('모든','universality'),('저항','lineage_sensitive_framing')]:
        if term in text:
            score += 1
            triggers.append(tt)
    if text.endswith('다.'):
        score += 1
        triggers.append('declarative_core')
    t = triggers[0] if triggers else 'declarative_core'
    return t, min(score/3,1.0)

def main():
    lines = [ln.strip() for ln in LECTURE.read_text(encoding='utf-8').splitlines() if ln.strip()]
    items=[]
    for i,line in enumerate(lines, start=1):
        t,score = classify(line)
        items.append({'sentence_id':f'S{i:03d}','sentence_text':line,'trigger_type':t,'trigger_score':round(score,2),'ssot_lock_recommended':score>=0.66,'fragment_split_required':('그리고' in line or ',' in line),'comparison_lattice_required':t in ['ranking_superiority','universality','therapeutic_implication','hybrid_high_risk'],'lineage_branch_required':t in ['lineage_sensitive_framing']})
    write_json(MAP, {'items':items})
    print(json.dumps({'status':'PASS','items':len(items)}, ensure_ascii=False))

if __name__ == '__main__':
    main()
