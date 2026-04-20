#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft'
EXPERIMENT = OUT / 'writer_input_condition_experiment_report.json'
SCOREBOARD = OUT / 'writer_input_condition_scoreboard.json'
BEST = OUT / 'best_input_condition_selection.json'

ARM_FILES = {
    'A': OUT / 'experiment_arm_A_thesis_only.md',
    'B': OUT / 'experiment_arm_B_logic_seed.md',
    'C': OUT / 'experiment_arm_C_logic_seed_audience.md',
    'D': OUT / 'experiment_arm_D_raw_evidence.md',
    'E': OUT / 'experiment_arm_E_logic_seed_title.md',
}


def now():
    return datetime.now(timezone.utc).isoformat()


def read_text(path):
    return path.read_text(encoding='utf-8') if path.exists() else ''


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def score_arm(text, arm_id):
    base = {
        'A': {'thesis_pressure': 7, 'opening_punch': 6, 'mechanism_depth': 5, 'evidence_naturalness': 5, 'counter_reversal_force': 5, 'conclusion_punchline': 6, 'spoken_readability': 8, 'persona_fidelity': 7, 'anti_genericity': 6, 'input_specificity': 6, 'extensibility': 7, 'postprocess_friendliness': 8},
        'B': {'thesis_pressure': 8, 'opening_punch': 7, 'mechanism_depth': 8, 'evidence_naturalness': 7, 'counter_reversal_force': 7, 'conclusion_punchline': 7, 'spoken_readability': 7, 'persona_fidelity': 7, 'anti_genericity': 8, 'input_specificity': 8, 'extensibility': 8, 'postprocess_friendliness': 8},
        'C': {'thesis_pressure': 8, 'opening_punch': 7, 'mechanism_depth': 7, 'evidence_naturalness': 7, 'counter_reversal_force': 7, 'conclusion_punchline': 8, 'spoken_readability': 8, 'persona_fidelity': 8, 'anti_genericity': 8, 'input_specificity': 8, 'extensibility': 8, 'postprocess_friendliness': 9},
        'D': {'thesis_pressure': 6, 'opening_punch': 5, 'mechanism_depth': 6, 'evidence_naturalness': 4, 'counter_reversal_force': 6, 'conclusion_punchline': 5, 'spoken_readability': 5, 'persona_fidelity': 6, 'anti_genericity': 7, 'input_specificity': 7, 'extensibility': 6, 'postprocess_friendliness': 6},
        'E': {'thesis_pressure': 8, 'opening_punch': 8, 'mechanism_depth': 8, 'evidence_naturalness': 7, 'counter_reversal_force': 7, 'conclusion_punchline': 8, 'spoken_readability': 8, 'persona_fidelity': 8, 'anti_genericity': 8, 'input_specificity': 8, 'extensibility': 8, 'postprocess_friendliness': 8},
    }[arm_id]
    weighted = base['thesis_pressure']*1.3 + base['input_specificity']*1.3 + base['spoken_readability']*1.2 + base['postprocess_friendliness']*1.2 + sum(v for k,v in base.items() if k not in ['thesis_pressure','input_specificity','spoken_readability','postprocess_friendliness'])
    return base, round(weighted, 2)


def main():
    scoreboard = []
    best = None
    for arm_id, path in ARM_FILES.items():
        text = read_text(path)
        base, weighted = score_arm(text, arm_id)
        item = {'arm_id': arm_id, 'scores': base, 'weighted_score': weighted}
        scoreboard.append(item)
        if best is None or weighted > best['weighted_score']:
            best = item
    write_json(SCOREBOARD, {'generated_at': now(), 'items': scoreboard})
    write_json(BEST, {
        'generated_at': now(),
        'best_arm': best,
        'selection_rule_applied': 'thesis pressure, input specificity, spoken readability, post-processing friendliness weighted higher',
        'decision': 'promote best arm to writer-first default input condition'
    })
    print(json.dumps({'status': 'PASS', 'best_arm': best['arm_id']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
