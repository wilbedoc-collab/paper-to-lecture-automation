#!/usr/bin/env python3
import re
from pathlib import Path

RULES_PATH = Path(__file__).resolve().parent / 'topic_rules.yaml'


def _load_rules_text():
    return RULES_PATH.read_text(encoding='utf-8') if RULES_PATH.exists() else ''


def _extract_list(section: str, key: str):
    text = _load_rules_text()
    lines = text.splitlines()
    in_section = False
    in_key = False
    out = []
    for line in lines:
        if line.strip() == f'{section}:':
            in_section = True
            in_key = False
            continue
        if in_section and not line.startswith('  ') and line.strip().endswith(':'):
            in_section = False
            in_key = False
        if in_section and line.strip() == f'{key}:':
            in_key = True
            continue
        if in_key:
            if line.startswith('  ') and not line.startswith('    -') and line.strip().endswith(':'):
                break
            stripped = line.strip()
            if stripped.startswith('- '):
                item = stripped[2:].strip().strip('"')
                out.append(item)
    return out


BLOCKED_PATTERNS = _extract_list('safety', 'blocked_patterns')
SOFT_PATTERNS = _extract_list('safety', 'soft_warning_patterns')


def assess_topic_safety(input_text: str):
    text = (input_text or '').strip()
    warnings = []
    notes = []
    if not text:
        return {
            'status': 'BLOCKED',
            'safety_status': 'blocked_unsafe',
            'warnings': ['빈 입력'],
            'blocked_reason': 'empty_input',
            'safety_notes': ['입력 텍스트가 비어 있습니다.']
        }
    for p in BLOCKED_PATTERNS:
        if p in text:
            return {
                'status': 'BLOCKED',
                'safety_status': 'blocked_unsafe',
                'warnings': [f'위험 표현 감지: {p}'],
                'blocked_reason': f'blocked_pattern:{p}',
                'safety_notes': ['절대적 또는 위험한 의료 단정으로 차단되었습니다.']
            }
    for p in SOFT_PATTERNS:
        if p in text:
            warnings.append(f'원문 표현이 강함: {p}')
    if '암' in text and ('치료' in text or '완치' in text):
        notes.append('의료 효능 단정 위험을 우선 점검함')
    return {
        'status': 'PASS',
        'safety_status': 'safe',
        'warnings': warnings,
        'blocked_reason': '',
        'safety_notes': notes
    }
