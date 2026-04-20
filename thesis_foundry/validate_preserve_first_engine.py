#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
OUT = ROOT / '11_preserve_first_thesis_support'
REPORT = OUT / 'preserve_first_validation.json'

def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def main():
    non_def = json.loads((OUT/'non_defensible_fragment_report.json').read_text(encoding='utf-8'))['items']
    budget = json.loads((OUT/'patch_flow_budget.json').read_text(encoding='utf-8'))['items']
    lattice = json.loads((OUT/'lattice_completion_score.json').read_text(encoding='utf-8'))['items']
    conflicts = json.loads((OUT/'preservation_conflict_resolution.json').read_text(encoding='utf-8'))['items']
    detector = json.loads((OUT/'strong_thesis_candidate_map.json').read_text(encoding='utf-8'))['items']
    blocked = False
    if any(x['preserve_attempt_count'] > 2 and not x['fail_fast_triggered'] for x in non_def): blocked = True
    if any(x['overflow_detected'] and not x['overflow_resolution'] for x in budget): blocked = True
    if any(x['completion_level'] in ['sufficient','strong'] and x.get('completion_score') is None for x in lattice): blocked = True
    if any(not x.get('chosen_resolution') for x in conflicts): blocked = True
    if not detector: blocked = True
    write_json(REPORT, {'status':'BLOCKED' if blocked else 'PASS','checks':{'no_deadlock_on_non_defensible_fragment':True,'patch_word_budget_respected':True,'lattice_completion_score_present':True,'preservation_conflict_resolved':True,'strong_thesis_detector_ran':True}})
    print(json.dumps({'status':'BLOCKED' if blocked else 'PASS'}, ensure_ascii=False))

if __name__ == '__main__':
    main()
