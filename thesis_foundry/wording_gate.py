#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CLAIM = ROOT / '00_router' / 'claim_strength_assessment.json'
OUT = ROOT / '00_router' / 'wording_policy.json'

POLICIES = {
    'direct_proof': {
        'allowed_expression_band': ['supports', 'demonstrates', 'shows', 'directly supports'],
        'caution_expression_band': ['avoid unsupported clinical overreach'],
        'blocked_expression_band': ['broader generalization than evidence supports']
    },
    'comparative_support': {
        'allowed_expression_band': ['may differ', 'may show a distinct profile', 'may be advantageous under some conditions'],
        'caution_expression_band': ['direct superiority 확정 금지 unless truly warranted'],
        'blocked_expression_band': ['clearly superior', 'proves better', 'is more regenerative than']
    },
    'bridge_supported': {
        'allowed_expression_band': ['may plausibly support', 'may justify discussion', 'directionally supported at bridge level'],
        'caution_expression_band': ['advantage 표현 제한적 사용'],
        'blocked_expression_band': ['better than', 'superior to', 'clinically more effective']
    },
    'mechanistic_support': {
        'allowed_expression_band': ['biologically plausible', 'mechanistically supported'],
        'caution_expression_band': ['clinical 확장 금지'],
        'blocked_expression_band': ['rejuvenates', 'clinically beneficial']
    },
    'hypothesis_level': {
        'allowed_expression_band': ['remains hypothesis-level', 'may plausibly differ', 'requires direct comparison'],
        'caution_expression_band': ['bridge evidence supports discussion, not establishment'],
        'blocked_expression_band': ['more advantageous than', 'evidence favors A over B', 'superior to', 'better than']
    },
    'insufficient': {
        'allowed_expression_band': ['evidence currently insufficient'],
        'caution_expression_band': ['not ready for defended thesis drafting'],
        'blocked_expression_band': ['substantive conclusion language']
    },
    'refuted_by_evidence': {
        'allowed_expression_band': ['is not supported by the current evidence balance', 'current literature weighs against the thesis'],
        'caution_expression_band': ['강한 반박 표현은 basis 명확할 때만'],
        'blocked_expression_band': ['neutral balancing language that hides clear counterevidence']
    }
}


def main():
    claim = json.loads(CLAIM.read_text(encoding='utf-8'))
    level = claim.get('claim_strength_level', 'insufficient')
    out = POLICIES.get(level, POLICIES['insufficient'])
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
