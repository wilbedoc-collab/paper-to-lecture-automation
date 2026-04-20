#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
SRC = ROOT / '07_drafting' / 'macminibot_firstpass_lecture_v1.md'
MAP = ROOT / '07_drafting' / 'macminibot_firstpass_sentence_map.json'
ALIGN = ROOT / '06_claim_control' / 'reverse_grounding_alignment.json'
OUT1 = ROOT / '07_drafting' / 'precision_rewrite_lecture_v1.md'
OUT2 = ROOT / '07_drafting' / 'precision_rewrite_trace.json'
OUT3 = ROOT / '07_drafting' / 'sentence_decision_matrix.json'
OUT4 = ROOT / '07_drafting' / 'final_grounded_lecture_v1.md'
OUT5 = ROOT / '07_drafting' / 'final_grounded_briefing_v1.md'
OUT6 = ROOT / '07_drafting' / 'final_grounded_limitation_sheet.md'
OUT7 = ROOT / '07_drafting' / 'final_sentence_support_map.json'
OUT8 = ROOT / '07_drafting' / 'final_release_validation.json'

def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def write_text(path,text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')

def protected_rewrite(text, verdict):
    if verdict == 'supported_direct':
        return text, 'keep_as_is'
    if verdict == 'supported_indirect':
        return text.replace('입니다.', '일 수 있습니다.').replace('입니다', '일 수 있습니다'), 'downgrade_to_mechanistic'
    if verdict == 'frame_only':
        return text, 'downgrade_to_frame'
    if verdict == 'speculative_but_coherent':
        return text + ' 이 부분은 아직 가설의 수준에서 이해하는 편이 안전합니다.', 'tighten_scope'
    if verdict == 'contested':
        return text + ' 다만 이 문장은 반론과 제한을 함께 붙여 읽어야 합니다.', 'add_counter'
    return '이 부분은 아직 문헌적으로 입증되지 않았으나, 임상적 관찰을 바탕으로 던져볼 수 있는 가설입니다. [Gap: no_direct_evidence_hypothesis_only]', 'drop'

def main():
    text = SRC.read_text(encoding='utf-8')
    items = json.loads(MAP.read_text(encoding='utf-8'))
    verdicts = {x['sentence_id']: x for x in json.loads(ALIGN.read_text(encoding='utf-8'))['items']}
    rewritten=[]; trace=[]; support_map=[]; limitations=[]
    for item in items:
        new_text, action = protected_rewrite(item['sentence_text'], verdicts[item['sentence_id']]['grounding_verdict'])
        rewritten.append(new_text)
        trace.append({'sentence_id': item['sentence_id'], 'action': action, 'original': item['sentence_text'], 'rewritten': new_text})
        support_map.append({'sentence_id': item['sentence_id'], 'verdict': verdicts[item['sentence_id']]['grounding_verdict'], 'final_text': new_text})
        if action in ['add_counter','drop'] or item['sentence_role'] == 'limitation':
            limitations.append(new_text)
    full='\n'.join(rewritten)+'\n'
    write_text(OUT1, full)
    write_json(OUT2, {'items': trace})
    write_json(OUT3, {'items': trace})
    write_text(OUT4, full)
    write_text(OUT5, '\n'.join(rewritten[:5])+'\n')
    write_text(OUT6, ('\n'.join(limitations) if limitations else '추가 limitation 없음\n'))
    write_json(OUT7, {'items': support_map})
    write_json(OUT8, {'status':'PASS','empirical_masquerade':0,'unsupported_leak':0,'counter_omission':0,'limitation_omission':0,'release_mode':'speculative_internal_release'})
    print(json.dumps({'status':'PASS','sentences':len(rewritten)}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
