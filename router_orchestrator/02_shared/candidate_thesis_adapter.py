#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPLORATION_CANDIDATES = Path('/Users/ahnbot/.openclaw/workspace/exploration_mapper/07_outputs/05_후보_thesis.md')
OUTDIR = ROOT / '04_outputs' / 'mixed_mode_plans'
RANKED = OUTDIR / 'candidate_thesis_ranked.md'
HANDOFF = OUTDIR / 'candidate_thesis_handoff.json'


def main():
    text = EXPLORATION_CANDIDATES.read_text(encoding='utf-8') if EXPLORATION_CANDIDATES.exists() else ''
    ranked = '# candidate_thesis_ranked\n\n## deferred\n- exploration output did not yet emit ranked theses; handoff remains placeholder-based.\n'
    handoff = {
        'project_spec_version': 'v2.2',
        'chosen_candidate_thesis': None,
        'strongest_evidence_clusters': [],
        'controversy_list': [],
        'suggested_lecture_structure_seeds': [],
        'known_pitfalls': ['No ranked candidate thesis available yet from exploration output.'],
        'hype_warnings': []
    }
    OUTDIR.mkdir(parents=True, exist_ok=True)
    RANKED.write_text(ranked, encoding='utf-8')
    HANDOFF.write_text(json.dumps(handoff, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'ranked': str(RANKED), 'handoff': str(HANDOFF), 'source_exists': bool(text)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
