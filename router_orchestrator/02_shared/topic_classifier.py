#!/usr/bin/env python3
try:
    from .topic_safety_gate import assess_topic_safety
except ImportError:
    from topic_safety_gate import assess_topic_safety


def classify_topic(input_text: str):
    safety = assess_topic_safety(input_text)
    if safety['safety_status'] != 'safe':
        return {
            'safety_status': safety['safety_status'],
            'input_mode': 'exploratory',
            'route_hint': 'exploration_mapper',
            'confidence': 1.0,
            'warnings': safety['warnings'],
            'blocked_reason': safety.get('blocked_reason', ''),
            'safety_notes': safety.get('safety_notes', [])
        }

    text = (input_text or '').strip()
    warnings = list(safety.get('warnings', []))

    if any(token in text for token in ['결정된다', '핵심은', '본질은']) or ('이다' in text and not any(token in text for token in ['관련 있는지', '정리해줘', '어떻게'])):
        mode = 'advocacy_thesis'
        route = 'thesis_foundry'
        confidence = 0.91
    elif any(token in text for token in ['관련 있는지', '검토해줘', '원인인지 결과인지', '평가']):
        mode = 'evaluative_thesis'
        route = 'thesis_foundry'
        confidence = 0.87
    else:
        mode = 'exploratory'
        route = 'exploration_mapper'
        confidence = 0.78

    if '관계' in text and mode == 'exploratory':
        warnings.append('범위가 넓어 exploratory로 분류함')
    return {
        'safety_status': 'safe',
        'input_mode': mode,
        'route_hint': route,
        'confidence': confidence,
        'warnings': warnings
    }
