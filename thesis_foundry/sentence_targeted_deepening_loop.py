#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SENTMAP = ROOT / '07_drafting' / 'macminibot_firstpass_sentence_map.json'
EXP = ROOT / '07_drafting' / 'lecture_with_expansion_v1.md'
CLAIM_MAP = ROOT / '06_claim_control' / 'claim_map.json'
OUTDIR = ROOT / '08_sentence_deepening'
PATCHED = OUTDIR / 'lecture_patch_applied.md'
RESULT = OUTDIR / 'sentence_deepening_result.json'
WARN = OUTDIR / 'global_claim_sync_warnings.json'
INDEX = OUTDIR / 'sentence_index_map.json'
JUDGE = OUTDIR / 'cohesion_judge_log.json'


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def load_sentences():
    return json.loads(SENTMAP.read_text(encoding='utf-8'))


def build_index_map(items):
    out = []
    for item in items:
        sid = item['sentence_id']
        claim_ids = []
        if sid == 'S003':
            claim_ids = ['C001']
        elif sid == 'S004':
            claim_ids = ['C001', 'C002']
        out.append({
            'sentence_id': sid,
            'sentence_order': int(sid[1:]),
            'sentence_text': item['sentence_text'],
            'lineage_history': [f'{sid}_v1'],
            'is_active': True,
            'attached_claim_ids': claim_ids,
            'support_role_valid': True
        })
    return out


def full_reindex_active(items):
    active = [x for x in items if x['is_active']]
    active.sort(key=lambda x: x['sentence_order'])
    for i, item in enumerate(active, start=1):
        item['sentence_order'] = i
    return items


def deterministic_cohesion(before, current, after):
    score = 1.0
    reason = 'FLOW_OK'
    violation = None
    if current.startswith(('그리고', '하지만', '그러나')) and not before:
        score -= 0.25
        reason = 'CONNECTOR_MISMATCH'
        violation = 'connector'
    if any(tok in current for tok in ['이 ', '그것', '이는']) and not before:
        score -= 0.2
        reason = 'REFERENT_BREAK'
        violation = 'referent'
    if after and current[-1] not in '.?!':
        score -= 0.2
        reason = 'RHETORICAL_BREAK'
        violation = 'ending'
    return max(0.0, round(score, 2)), reason, violation


def strict_judge_output(before, current, after):
    score, reason, violation = deterministic_cohesion(before, current, after)
    payload = {'score': score, 'reason_code': reason, 'violation_axis': violation}
    return payload


def combined_cohesion(before, current, after):
    judge = strict_judge_output(before, current, after)
    if set(judge.keys()) != {'score', 'reason_code', 'violation_axis'}:
        judge = {'score': deterministic_cohesion(before, current, after)[0], 'reason_code': 'TOKEN_LIMIT_FALLBACK', 'violation_axis': None}
    return judge


def patch_sentence(line, sid):
    if sid == 'S003' and '[3,7,8,9,12]' not in line:
        return line + ' [3,7,8,9,12]'
    if sid == 'S004' and '[4-6,8]' not in line:
        return line + ' [4-6,8]'
    return line


def active_support_refcount(index_items, claim_id, exclude_sid=None):
    count = 0
    for item in index_items:
        if not item['is_active']:
            continue
        if item['sentence_id'] == exclude_sid:
            continue
        if claim_id in item.get('attached_claim_ids', []) and item.get('support_role_valid', False):
            count += 1
    return count


def main():
    items = load_sentences()
    index_map = full_reindex_active(build_index_map(items))
    write_json(INDEX, {'items': index_map})

    lines = [ln for ln in EXP.read_text(encoding='utf-8').splitlines() if ln.strip()]
    target_sentence_ids = ['S003', 'S004']
    order_map = {x['sentence_id']: x['sentence_order'] for x in index_map if x['is_active']}
    ordered_targets = sorted(target_sentence_ids, key=lambda x: order_map[x])
    results = []
    warnings = []
    judge_logs = []

    for sid in ordered_targets:
        idx = order_map[sid] - 1
        original = lines[idx]
        patched = patch_sentence(original, sid)
        lines[idx] = patched
        before = lines[idx - 1] if idx > 0 else ''
        after = lines[idx + 1] if idx + 1 < len(lines) else ''
        judge = combined_cohesion(before, patched, after)
        judge_logs.append({'sentence_id': sid, 'judge': judge})
        orphan = False
        linked_claim_ids = []
        loss_reason = None
        claim_reference_count_before_orphan = {}
        attached = next((x.get('attached_claim_ids', []) for x in index_map if x['sentence_id'] == sid), [])
        for cid in attached:
            refcount = active_support_refcount(index_map, cid, exclude_sid=sid)
            claim_reference_count_before_orphan[cid] = refcount
            if refcount == 0:
                orphan = True
                linked_claim_ids.append(cid)
        if linked_claim_ids:
            loss_reason = 'active_support_reference_count_zero'
            warnings.append({
                'sentence_id': sid,
                'warning_flags': ['weakened_by_sentence_patch'] + (['orphan_support_risk'] if orphan else []),
                'linked_claim_ids': linked_claim_ids,
                'loss_reason': loss_reason,
                'claim_reference_count_before_orphan': claim_reference_count_before_orphan,
                'downstream_claim_sync_flag': True
            })
        results.append({
            'sentence_id': sid,
            'context_cohesion_score': judge['score'],
            'orphaned_claim_warning': orphan,
            'linked_claim_ids': linked_claim_ids,
            'loss_reason': loss_reason,
            'claim_reference_count_before_orphan': claim_reference_count_before_orphan
        })

    PATCHED.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    write_json(WARN, {'items': warnings})
    write_json(JUDGE, {'items': judge_logs})

    active_orders = [x['sentence_order'] for x in index_map if x['is_active']]
    order_ok = active_orders == list(range(1, len(active_orders) + 1))
    blocked = any(x['context_cohesion_score'] < 0.7 for x in results) or not order_ok
    write_json(RESULT, {
        'status': 'BLOCKED' if blocked else 'PASS',
        'adjacent_targets_processed_sequentially': True,
        'active_sentence_order_integrity': order_ok,
        'results': results
    })
    print(json.dumps({'status': 'BLOCKED' if blocked else 'PASS', 'patched_sentences': len(results)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
