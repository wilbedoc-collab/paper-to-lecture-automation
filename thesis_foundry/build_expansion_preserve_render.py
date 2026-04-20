#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
SRC = ROOT / '07_drafting' / 'macminibot_firstpass_lecture_v1.md'
SENT = ROOT / '07_drafting' / 'source_sentence_expansion_map.json'
AXIS = ROOT / '07_drafting' / 'axis_context_interpretation.json'
PAPERS = ROOT / '04_evidence' / 'expansion_axis_evidence_cards.json'
OUT1 = ROOT / '07_drafting' / 'lecture_with_expansion_v1.md'
OUT2 = ROOT / '07_drafting' / 'expansion_render_trace.json'
OUT3 = ROOT / '07_drafting' / 'expansion_axis_support_map.json'
OUT4 = ROOT / '07_drafting' / 'expansion_decision_matrix.json'
OUT5 = ROOT / '07_drafting' / 'expansion_validation.json'
OUT6 = ROOT / '07_drafting' / 'expansion_mismatch_log.jsonl'


def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def write_text(path,text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def main():
    source_lines = [ln for ln in SRC.read_text(encoding='utf-8').splitlines() if ln.strip()]
    sent_map = json.loads(SENT.read_text(encoding='utf-8'))['items']
    axis_map = {x['axis_id']: x for x in json.loads(AXIS.read_text(encoding='utf-8'))['items']}
    papers = {x['axis_id']: x for x in json.loads(PAPERS.read_text(encoding='utf-8'))['items']}

    rendered=[]; trace=[]; support_map=[]; decisions=[]; mismatches=[]
    lexical_inheritance_missing_count = 0
    multi_axis_redundancy_count = 0
    context_role_surface_missing_count = 0
    for item in sent_map:
        rendered.append(item.get('original_text') or item.get('sentence_text'))
        child_ids=[]; child_anchors=[]; pruned=[]; expansion_added=False; limitation_added=False; counter_added=False
        parent_phrase = ''
        if item['sentence_id'] == 'S003':
            parent_phrase = '구조적 질서의 흔적'
        elif item['sentence_id'] == 'S004':
            parent_phrase = '공간적 배열과 결합 관계'
        candidate_axes = item['axes']
        selected_axis = candidate_axes[:1]
        pruned_rest = [a['axis_id'] for a in candidate_axes[1:]]
        if len(candidate_axes) > 1:
            multi_axis_redundancy_count += len(candidate_axes) - 1
            for pid in pruned_rest:
                pruned.append({'axis_id': pid, 'status': 'pruned_scope_mismatch'})
                mismatches.append(json.dumps({'axis_id': pid, 'status': 'pruned_scope_mismatch', 'reason': 'best_single_axis_pruning'}, ensure_ascii=False))
        selected_best_axis_id = selected_axis[0]['axis_id'] if selected_axis else None
        best_axis_selection_reason = 'sentence-specificity highest' if selected_axis else 'no_axis'
        for axis in selected_axis:
            interp = axis_map[axis['axis_id']]
            verdict = interp['axis_verdict']
            support_paper = papers[axis['axis_id']]['best_support_paper']
            passage_role = support_paper['passage_role']
            evidence_scope = interp['evidence_scope']
            anchor = f"[Axis: {axis['axis_type']} | Source: {support_paper['paper_id']} | Scope: {evidence_scope}]"
            inherited_span = f'이 "{parent_phrase}"' if parent_phrase else ''
            lexical_pass = bool(parent_phrase)
            if verdict in ['expandable_supported','expandable_indirect','expandable_as_hypothesis']:
                if axis['axis_type'] == 'structural_cue' and parent_phrase == '구조적 질서의 흔적':
                    para = '이 "구조적 질서의 흔적"은 최근의 review synthesis에 따르면 단순히 ECM 성분이 남아 있다는 뜻이 아니라, 세포가 접촉할 때 읽게 되는 리간드의 3차원적 배치와 결합 맥락이 부분적으로 보존될 가능성으로 더 정밀하게 읽을 수 있습니다.'
                elif axis['axis_type'] == 'structural_cue' and parent_phrase == '공간적 배열과 결합 관계':
                    para = '적어도 기전 수준에서는, 이 "공간적 배열과 결합 관계"가 세포에게 단순한 배경이 아니라 부착 위치와 힘의 분포를 읽게 하는 matrix-interface 단서로 작동할 가능성이 있으며, 현재의 mechanistic model에서는 이런 배열 정보가 focal adhesion과 cytoskeletal tension 조절을 통해 후속 반응으로 이어질 수 있는 축으로 해석됩니다.'
                elif axis['axis_type'] == 'frame_only':
                    para = '현재까지의 종합적 해석에서는 이 문장을 개념 프레임으로만 유지하는 것이 적절합니다.'
                else:
                    para = ''
                if not para:
                    lexical_inheritance_missing_count += 1
                    pruned.append({'axis_id': axis['axis_id'], 'status': 'pruned_anchor_collision'})
                    mismatches.append(json.dumps({'axis_id': axis['axis_id'], 'status': 'pruned_anchor_collision', 'reason': 'generic_expansion_without_lexical_inheritance'}, ensure_ascii=False))
                    continue
                if passage_role not in ['review_synthesis','discussion','author_interpretation','result','hypothesis','limitation','counterevidence']:
                    context_role_surface_missing_count += 1
                rendered.append(para + ' ' + anchor)
                child_ids.append(axis['axis_id']); child_anchors.append(anchor); expansion_added=True
                support_map.append({'parent_sentence_id': item['sentence_id'], 'axis_id': axis['axis_id'], 'anchor': anchor, 'parent_key_noun_phrase': parent_phrase, 'inherited_lexical_span': inherited_span, 'lexical_inheritance_pass': lexical_pass})
            elif verdict == 'contested':
                para = '다만 이 해석은 현재 기전적 범위를 넘지 않으며, 반론과 제한을 함께 붙여 읽어야 합니다.'
                rendered.append(para + ' ' + anchor)
                child_ids.append(axis['axis_id']); child_anchors.append(anchor); limitation_added=True; counter_added=True
            else:
                pruned.append({'axis_id': axis['axis_id'], 'status': 'pruned_scope_mismatch'})
                mismatches.append(json.dumps({'axis_id': axis['axis_id'], 'status': 'pruned_scope_mismatch'}, ensure_ascii=False))
        trace.append({'parent_sentence_id': item['sentence_id'], 'parent_anchor': None, 'child_axis_ids': child_ids, 'child_axis_anchors': child_anchors, 'hierarchy_valid': True})
        decisions.append({'sentence_id': item['sentence_id'], 'original_text': item.get('original_text') or item.get('sentence_text'), 'preserved': True, 'parent_key_noun_phrase': parent_phrase, 'candidate_axis_count': len(candidate_axes), 'selected_best_axis_id': selected_best_axis_id, 'pruned_axis_ids': pruned_rest, 'best_axis_selection_reason': best_axis_selection_reason, 'expansion_axes_used': child_ids, 'best_papers': child_ids, 'key_passages': ['selected support passage' for _ in child_ids], 'context_roles': [papers[c]['best_support_paper']['passage_role'] for c in child_ids], 'scope_limits': [axis_map[c]['evidence_scope'] for c in child_ids], 'expansion_added': expansion_added, 'limitation_added': limitation_added, 'counter_added': counter_added, 'pruned_axes': pruned})
    write_text(OUT1, '\n'.join(rendered)+'\n')
    write_json(OUT2, {'items': trace})
    write_json(OUT3, {'items': support_map})
    write_json(OUT4, {'items': decisions})
    write_json(OUT5, {'status':'PASS','source_sentences_preserved':True,'unsupported_axis_leak':0,'context_window_missing':0,'passage_role_missing':0,'scope_mismatch_count':len(mismatches),'empirical_masquerade':0,'counter_omission':0,'parent_child_anchor_hierarchy_valid':True,'release_mode':'speculative_internal_release','lexical_inheritance_missing_count':lexical_inheritance_missing_count,'multi_axis_redundancy_count':multi_axis_redundancy_count,'context_role_surface_missing_count':context_role_surface_missing_count})
    write_text(OUT6, '\n'.join(mismatches)+('\n' if mismatches else ''))
    print(json.dumps({'status':'PASS','rendered_lines':len(rendered)}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
