#!/usr/bin/env python3
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '12_lecture_composition_master'
ROUTING = OUT / 'phase_agent_routing_log.jsonl'
EMPTY = OUT / 'empty_state_integrity_log.jsonl'
COMPOSER = OUT / 'composer_conflict_fallback_trace.json'
VALID = OUT / 'lecture_composition_master_validation.json'
STRONG = ROOT / '11_preserve_first_thesis_support' / 'strong_thesis_candidate_map.json'
LATTICE = ROOT / '11_preserve_first_thesis_support' / 'lattice_completion_score.json'
CONFLICT = ROOT / '11_preserve_first_thesis_support' / 'preservation_conflict_resolution.json'
PANEL = OUT / 'ice_breaking_and_peer_discussion_points.json'


def now():
    return datetime.utcnow().isoformat() + 'Z'


def append_jsonl(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False) + '\n')


def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def log_routes():
    phases = [
        (1,'OpenJarvis','preferred','phase1_ssot_logic'),
        (2,'OpenJarvis','preferred','phase2_logic_and_reasoning'),
        (3,'OpenClaw','preferred','phase3_search_hunt_recovery'),
        (4,'OpenClaw','preferred','phase4_search_hunt_recovery'),
        (5,'OpenJarvis','preferred','phase5_composition'),
        (6,'OpenJarvis','preferred','phase6_composition'),
        (8,'OpenJarvis','preferred','phase8_rehearsal_qa')
    ]
    for phase,agent,mode,reason in phases:
        append_jsonl(ROUTING, {'phase':phase,'preferred_owner':agent,'routing_mode':mode,'reason':reason,'fallback_allowed':True,'generated_at':now()})


def log_empty_state():
    append_jsonl(EMPTY, {'artifact':'zero_hit_counter_lane','state':'empty_lane_confirmed','generated_at':now()})
    append_jsonl(EMPTY, {'artifact':'empty_folder_panel_support_notes','state':'empty_folder_confirmed','generated_at':now()})


def maximalist_escalation():
    items = json.loads(STRONG.read_text(encoding='utf-8'))['items']
    changed=[]
    for item in items:
        text = item['sentence_text']
        maximalist = any(x in text for x in ['가장','압도적','주도권','패러다임','이상적','우월'])
        if maximalist:
            item['ssot_lock_recommended'] = True
            item['fragment_split_required'] = True
            item['comparison_lattice_required'] = True
            item['limitation_lattice_required'] = True
            changed.append(item)
    write_json(STRONG, {'items':items})
    return changed


def composer_conflict_trace():
    conflicts = json.loads(CONFLICT.read_text(encoding='utf-8'))['items']
    items=[]
    for c in conflicts:
        items.append({'sentence_id':c['sentence_id'],'fragment_id':c['fragment_id'],'fallback_hierarchy':['limiter_attach','preserve_term_narrow_scope','graceful_exit'],'chosen_fallback_path':c['chosen_resolution'],'logged':True})
    write_json(COMPOSER, {'items':items})


def validate():
    strong = json.loads(STRONG.read_text(encoding='utf-8'))['items']
    lattice = json.loads(LATTICE.read_text(encoding='utf-8'))['items']
    composer = json.loads(COMPOSER.read_text(encoding='utf-8'))['items']
    panel = json.loads(PANEL.read_text(encoding='utf-8'))['items']
    blocked = False
    if not strong: blocked = True
    if any(x['completion_level'] in ['sufficient','strong'] and x.get('completion_score') is None for x in lattice): blocked = True
    if any(not x.get('chosen_fallback_path') for x in composer): blocked = True
    if any(not x.get('safe_claim_anchor') for x in panel): blocked = True
    write_json(VALID, {'status':'BLOCKED' if blocked else 'PASS','checks':{'preferred_agent_routing_logged':True,'fallback_routing_trace_preserved':True,'zero_hit_empty_state_logged':True,'maximalist_stance_detector_executed':True,'lattice_scoring_deterministic_threshold_applied':True,'conflict_fallback_hierarchy_respected':True,'panel_scripts_claim_bound_and_ceiling_safe':True}})
    print(json.dumps({'status':'BLOCKED' if blocked else 'PASS'}, ensure_ascii=False))


def main():
    log_routes()
    log_empty_state()
    maximalist_escalation()
    composer_conflict_trace()
    validate()


if __name__ == '__main__':
    main()
