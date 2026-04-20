#!/usr/bin/env python3
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CARDS = ROOT / '04_evidence' / 'evidence_cards.json'
REPORT = ROOT / '04_evidence' / 'evidence_cards_semantic_quality_report.json'
LOG = ROOT / '04_evidence' / 'evidence_cards_semantic_quality_log.jsonl'


def load_json(path, default=None):
    if not Path(path).exists():
        return default
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def write_jsonl(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open('w', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')


def now():
    return datetime.now(timezone.utc).isoformat()


def salvage_context(card):
    txt = ' '.join([
        card.get('retrieval_guardrail_note', ''),
        card.get('promotion_reason', ''),
        card.get('direction_guess', ''),
        ' '.join(card.get('semantic_risk_flags', [])) if isinstance(card.get('semantic_risk_flags'), list) else ''
    ]).lower()
    return any(token in txt for token in ['salvage', 'hidden evidence', 'ambiguous_requires_fulltext']) or card.get('salvage_candidate_tag', False)


def metadata_cross_check(card):
    species = card.get('species_context', 'unknown')
    tissue = card.get('tissue_context', 'unknown')
    study_type = card.get('study_type_guess', 'unknown')
    finding = (card.get('short_finding') or '').lower()
    risk = []
    faithfulness = 3
    directness = card.get('directness_guess', 'unknown')
    nonhuman_markers = {'animal', 'in_vitro', 'ex_vivo', 'nonhuman'}
    if species in nonhuman_markers and any(token in finding for token in ['patient', 'clinical', 'human', 'subjects', 'rejuvenates human skin']):
        risk.append('species_escalation')
        faithfulness = 1
        if directness == 'direct_human':
            directness = 'translational'
    return risk, faithfulness, directness


def deterministic_repair(card, logs):
    suggestion = card.get('repair_suggestion')
    if suggestion:
        candidate = suggestion.strip()
        original = (card.get('short_finding') or '').strip()
        if candidate and len(candidate) <= len(original) + 20 and 'proves' not in candidate.lower():
            card['short_finding'] = candidate
            logs.append({'timestamp': now(), 'source_id': card.get('source_id'), 'stage': 'repair', 'status': 'WARN', 'issue_code': 'LLM_REPAIR_APPLIED', 'short_message': 'narrowed repair accepted'})
            return card
    source_chunks = card.get('source_chunks') or []
    fallback = source_chunks[0] if source_chunks else card.get('title', '')
    card['short_finding'] = fallback
    flags = card.setdefault('semantic_risk_flags', [])
    if 'forced_raw_chunk_fallback' not in flags:
        flags.append('forced_raw_chunk_fallback')
    card['downstream_compatibility'] = 'warn'
    logs.append({'timestamp': now(), 'source_id': card.get('source_id'), 'stage': 'repair', 'status': 'WARN', 'issue_code': 'FORCED_RAW_CHUNK_FALLBACK', 'short_message': 'raw chunk fallback applied'})
    return card


def dedupe_preserve(cards):
    seen = {}
    preserved = []
    for card in cards:
        cluster = card.get('duplicate_cluster_id') or card.get('source_id')
        attach = card.get('attachability_score', 0)
        status = card.get('semantic_status', '')
        if cluster not in seen:
            seen[cluster] = card
        else:
            current = seen[cluster]
            if attach > current.get('attachability_score', 0):
                seen[cluster] = card
    for cluster, card in seen.items():
        if card.get('attachability_score', 0) >= 2 and card.get('semantic_status') not in {'pass_active'}:
            card['semantic_status'] = 'pass_supporting_pool'
            card['downstream_compatibility'] = 'warn'
        preserved.append(card)
    return preserved


def main():
    cards = load_json(CARDS, [])
    logs = []
    output = []
    overall = 'PASS'

    for card in cards:
        card.setdefault('short_finding', card.get('title', ''))
        card.setdefault('source_chunks', [card.get('title', '')])
        card.setdefault('species_context', 'unknown')
        card.setdefault('tissue_context', 'unknown')
        card.setdefault('study_type_guess', 'unknown')
        card.setdefault('semantic_risk_flags', [])
        card.setdefault('attachability_score', 2)
        card.setdefault('faithfulness_score', 2)
        card.setdefault('downstream_compatibility', 'warn')
        card.setdefault('semantic_status', 'warn_repairable')

        salvage = salvage_context(card)
        risk, faithfulness, downgraded_directness = metadata_cross_check(card)
        card['semantic_risk_flags'].extend([r for r in risk if r not in card['semantic_risk_flags']])
        card['faithfulness_score'] = min(card.get('faithfulness_score', 2), faithfulness)
        card['directness_guess'] = downgraded_directness

        if card['faithfulness_score'] <= 1:
            card = deterministic_repair(card, logs)
            if salvage:
                card['semantic_status'] = 'warn_repairable'
                card['downstream_compatibility'] = 'warn'
            else:
                card['semantic_status'] = 'blocked'
                overall = 'BLOCKED'

        if salvage and card.get('attachability_score', 0) == 2 and card.get('faithfulness_score', 0) == 2:
            if card['semantic_status'] == 'blocked':
                card['semantic_status'] = 'warn_repairable'
            elif card['semantic_status'] not in {'warn_repairable', 'pass_supporting_pool'}:
                card['semantic_status'] = 'warn_repairable'
            card['downstream_compatibility'] = 'warn'

        output.append(card)

    output = dedupe_preserve(output)

    status_counts = {'pass_active': 0, 'pass_supporting_pool': 0, 'warn_repairable': 0, 'blocked': 0}
    for card in output:
        status_counts[card['semantic_status']] = status_counts.get(card['semantic_status'], 0) + 1
        if card['semantic_status'] == 'blocked':
            overall = 'BLOCKED'
        elif overall == 'PASS' and card['semantic_status'] in {'warn_repairable', 'pass_supporting_pool'}:
            overall = 'WARN'

    report = {
        'validated_at': now(),
        'status': overall,
        'total_cards': len(output),
        'status_counts': status_counts,
        'cards': output
    }
    write_json(CARDS, output)
    write_json(REPORT, report)
    write_jsonl(LOG, logs)
    print(json.dumps({'status': overall, 'total_cards': len(output), 'status_counts': status_counts}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
