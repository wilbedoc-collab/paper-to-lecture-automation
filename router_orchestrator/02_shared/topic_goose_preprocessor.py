#!/usr/bin/env python3
from pathlib import Path


def should_use_preprocessing(input_text: str):
    text = (input_text or '').strip()
    if not text:
        return False
    long_enough = len(text) >= 180
    multiline = text.count('\n') >= 3
    note_like = any(token in text for token in ['예시', '반론', '메모', '초안'])
    return long_enough or multiline or note_like


def preprocess_topic_note(input_text: str):
    text = (input_text or '').strip()
    used = should_use_preprocessing(text)
    condensed = text
    method = 'raw_passthrough'
    warnings = []
    if used:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if lines:
            condensed = ' '.join(lines[:3])
        if len(condensed) > 240:
            condensed = condensed[:240].rstrip() + '...'
        method = 'goose_note_condensation_optional_emulated'
        warnings.append('long_context_note_condensation_applied')
    return {
        'preprocessing_used': used,
        'preprocessing_source': method,
        'preprocessing_text': condensed,
        'warnings': warnings,
        'preprocessing_artifact_path': ''
    }
