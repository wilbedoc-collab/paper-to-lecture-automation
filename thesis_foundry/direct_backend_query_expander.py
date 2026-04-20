#!/usr/bin/env python3
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INTAKE = ROOT / '01_intake' / 'topic_spec_normalized.json'
OUTPUT = ROOT / '01_intake' / 'ranked_query_payload.json'
VALIDATED = ROOT / '01_intake' / 'ranked_query_payload_validated.json'
DIRECT_URL = 'http://localhost:11434/v1/chat/completions'
MODEL = 'gemma4:26b'
TIMEOUT_SECONDS = 180
MAX_TOKENS = 120


def load_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path: Path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def build_prompt(spec: dict) -> str:
    seed_keywords = ', '.join((spec.get('keywords_support') or [])[:3])
    thesis_type = (spec.get('thesis_type') or '').strip()
    type_guidance = {
        'mechanism_thesis': 'Return 3 lines focused on dermal or acellular dermal matrix skin regeneration context. Prefer dermal, acellular dermal matrix, wound healing, skin regeneration, fibroblast recruitment, extracellular matrix remodeling. Avoid broad particulate pollution or unrelated cell-system phrasing.',
        'comparison_thesis': 'Return 3 lines with these roles: line 1 comparative phrase using micronized or particulate and sheet-type acellular dermal matrix; line 2 host response or integration or remodeling phrase in wound healing; line 3 proxy phrase for skin regeneration, dermal repair, or anti-aging support. Prefer particulate, micronized, sheet-type, acellular dermal matrix, host integration, cell infiltration, remodeling, skin regeneration, dermal repair.',
        'safety_thesis': 'Prefer risk and adverse outcome terms such as inflammation, fibrosis, adverse events, foreign body response, safety profile.',
    }.get(thesis_type, 'Prefer domain-specific biomedical search terms over generic wording.')
    return f'''Return exactly 3 search query lines.
No explanation.
No numbering.
No bullets.
No markdown.
Each line must be a short PubMed-style search phrase.
Use 2 to 5 core biomedical terms.
Do not write generic sentences.
Do not use explanatory wording.
Minimize interpretive wording.
Prefer domain-specific indexed or abstract-style terms.
{type_guidance}
Good style example:
acellular dermal matrix wound healing
Topic:
main_thesis: {spec.get('main_thesis', '').strip()}
thesis_type: {thesis_type}
domain: {spec.get('target_domain', '').strip()}
support keywords: {seed_keywords}
'''


def call_direct_backend(prompt: str) -> str:
    payload = {
        'model': MODEL,
        'messages': [{'role': 'user', 'content': prompt}],
        'max_tokens': MAX_TOKENS,
        'temperature': 0,
        'reasoning_effort': 'none',
    }
    req = urllib.request.Request(
        DIRECT_URL,
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
        body = json.loads(resp.read().decode('utf-8'))
    return body['choices'][0]['message'].get('content', '') or ''


def normalize_query_phrase(line: str) -> str:
    lowered = line.strip().lower()
    for token in ['efficacy', 'potential', 'translational', 'advantageous', 'advantage', 'mechanism', 'comparison']:
        lowered = lowered.replace(token, ' ')
    lowered = lowered.replace('versus', ' ')
    lowered = lowered.replace('vs.', ' ')
    lowered = lowered.replace('vs', ' ')
    words = [w for w in lowered.split() if w]
    return ' '.join(words[:5])


def parse_query_lines(text: str) -> list[str]:
    lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith('-') or line.startswith('*'):
            line = line[1:].strip()
        if len(line) > 2 and line[0].isdigit() and line[1] in '.)':
            line = line[2:].strip()
        normalized = normalize_query_phrase(line)
        if normalized:
            lines.append(normalized)
    return lines[:3]


def evaluate_line_quality(spec: dict, lines: list[str]) -> dict:
    domain_text = ' '.join([
        spec.get('main_thesis', ''),
        spec.get('target_domain', ''),
        ' '.join(spec.get('keywords_support') or []),
    ]).lower()
    generic_terms = {'search', 'query', 'literature', 'study', 'research', 'how to'}
    unique_lines = {line.strip().lower() for line in lines if line.strip()}
    specificity_hits = 0
    direct_hits = 0
    non_generic_hits = 0
    for line in lines:
        lowered = line.lower()
        if any(token in lowered for token in ['matrix', 'ecm', 'dermal', 'fibroblast', 'wound', 'regeneration', 'aging', 'particulate', 'sheet']):
            specificity_hits += 1
        if any(token in domain_text for token in lowered.split()[:3]) or any(token in lowered for token in ['versus', 'comparison', 'mechanism', 'fibroblast', 'matrikine']):
            direct_hits += 1
        if not any(term in lowered for term in generic_terms):
            non_generic_hits += 1
    return {
        'directness': round(direct_hits / max(len(lines), 1), 3),
        'specificity': round(specificity_hits / max(len(lines), 1), 3),
        'non_genericness': round(non_generic_hits / max(len(lines), 1), 3),
        'diversity': round(len(unique_lines) / max(len(lines), 1), 3),
    }


def build_ranked_payload(spec: dict, lines: list[str]) -> dict:
    payload = {
        'main_thesis': spec.get('main_thesis', '').strip(),
        'thesis_type': spec.get('thesis_type', '').strip(),
        'queries_core': [],
        'queries_mechanism': [],
        'queries_counter': [],
        'queries_proxy': [],
        'queries_trend': [],
        'queries_creative_bridge': [],
        'metadata': {
            'generator': 'nanobot+python',
            'style': 'mvp-laned',
            'domain': spec.get('target_domain', '').strip() or 'unknown',
        },
    }
    if len(lines) >= 1:
        payload['queries_core'].append({'rank': 1, 'query': lines[0], 'priority_reason': 'direct thesis match'})
    if len(lines) >= 2:
        payload['queries_mechanism'].append({'rank': 1, 'query': lines[1], 'priority_reason': 'high mechanistic yield'})
    if len(lines) >= 3:
        payload['queries_proxy'].append({'rank': 1, 'query': lines[2], 'priority_reason': 'proxy evidence value'})
    return payload


def main():
    spec = load_json(INTAKE)
    prompt = build_prompt(spec)
    content = call_direct_backend(prompt)
    lines = parse_query_lines(content)
    if not lines:
        print('[direct_backend_query_expander_failed] no query lines extracted', file=sys.stderr)
        sys.exit(1)
    payload = build_ranked_payload(spec, lines)
    quality = evaluate_line_quality(spec, lines)
    write_json(OUTPUT, payload)
    print(json.dumps({'output': str(OUTPUT), 'line_count': len(lines), 'lines': lines, 'quality': quality}, ensure_ascii=False))


if __name__ == '__main__':
    main()
