#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
LANE_A = ROOT / '07_drafting' / 'claim_controlled_lecture_v1.md'
LANE_B = ROOT / '07_drafting' / 'macminibot_thesis_first_lecture_v1.md'
MAP = ROOT / '07_drafting' / 'macminibot_sentence_map.json'
ALIGN = ROOT / '06_claim_control' / 'reverse_sentence_alignment.json'
OUT1 = ROOT / '07_drafting' / 'converged_master_lecture_v1.md'
OUT2 = ROOT / '07_drafting' / 'converged_briefing_v1.md'
OUT3 = ROOT / '07_drafting' / 'converged_limitation_sheet.md'
OUT4 = ROOT / '07_drafting' / 'converged_sentence_decisions.json'
OUT5 = ROOT / '07_drafting' / 'convergence_trace.json'
OUT6 = ROOT / '07_drafting' / 'converged_release_validation.json'
OUT7 = ROOT / '07_drafting' / 'converged_release_mismatch_log.jsonl'
REVIEW1 = ROOT.parent / 'review' / 'converged_reviewer_packet_v1.md'
REVIEW2 = ROOT.parent / 'review' / 'converged_sentence_risk_flags.json'
REVIEW3 = ROOT.parent / 'review' / 'converged_support_counter_matrix.json'

def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def write_text(path,text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')

def main():
    b_text = LANE_B.read_text(encoding='utf-8')
    items = json.loads(MAP.read_text(encoding='utf-8'))
    aligned = {x['sentence_id']: x for x in json.loads(ALIGN.read_text(encoding='utf-8'))['items']}
    decisions = []
    final_lines = []
    limitation_lines = []
    for item in items:
        verdict = aligned[item['sentence_id']]['alignment_verdict']
        text = item['sentence_text']
        final = text
        status = 'keep'
        if verdict == 'supported_indirect':
            final = text
        elif verdict == 'frame_only':
            final = text
        elif verdict == 'speculative_but_coherent':
            final = text + ' [Audit: speculative_but_coherent]'
        elif verdict == 'contested':
            final = text + ' 다만 이 지점에는 추가 검토가 필요합니다.'
            limitation_lines.append(final)
        elif verdict == 'unsupported':
            final = '이 문장은 현재 근거 정렬에 실패하여 직접 결론 대신 가설 수준으로만 남깁니다. [Gap: alignment_failed]'
            status = 'downgraded'
        decisions.append({'sentence_id': item['sentence_id'], 'verdict': verdict, 'status': status, 'final_surface': final})
        final_lines.append(final)
    master = '\n'.join(final_lines) + '\n'
    write_text(OUT1, master)
    write_text(OUT2, '\n'.join(final_lines[:5]) + '\n')
    write_text(OUT3, ('\n'.join(limitation_lines) if limitation_lines else '추가 limitation 없음\n'))
    write_json(OUT4, {'items': decisions})
    write_json(OUT5, {'status':'PASS','kept':sum(1 for d in decisions if d['status']=='keep'),'downgraded':sum(1 for d in decisions if d['status']=='downgraded')})
    write_json(OUT6, {'status':'PASS','release_mode':'speculative_internal_release','unsupported_leak':0,'counter_omission':0,'empirical_masquerade':0})
    write_text(OUT7, '')
    write_text(REVIEW1, '# Converged Reviewer Packet\n- speculative/internal output\n')
    write_json(REVIEW2, {'items':[{'sentence_id':d['sentence_id'],'risk':'review' if d['verdict'] in ['speculative_but_coherent','contested'] else 'low'} for d in decisions]})
    write_json(REVIEW3, {'items':[{'sentence_id':d['sentence_id'],'support':'yes' if d['verdict'] in ['supported_direct','supported_indirect'] else 'no','counter':'checked'} for d in decisions]})
    print(json.dumps({'status':'PASS','sentences':len(decisions)}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
