#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROUTER = ROOT / '00_router' / 'question_router_output.json'
CLAIM = ROOT / '00_router' / 'claim_strength_assessment.json'
OUT = ROOT / '00_router' / 'mode_selection.json'


def main():
    router = json.loads(ROUTER.read_text(encoding='utf-8'))
    claim = json.loads(CLAIM.read_text(encoding='utf-8'))
    primary = router.get('primary_question_type')
    level = claim.get('claim_strength_level')
    draft_mode = claim.get('draft_mode')

    selection = {
        'primary_question_type': primary,
        'claim_strength_level': level,
        'selected_mode': draft_mode,
        'mode_reason': f'primary={primary}, strength={level}'
    }
    OUT.write_text(json.dumps(selection, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(selection, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
