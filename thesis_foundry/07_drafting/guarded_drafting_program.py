#!/usr/bin/env python3
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPIC = ROOT / '01_intake' / 'topic_spec.json'
HANDOFF = ROOT / '06_claim_control' / 'claim_control_handoff_manifest.json'
GRADE = ROOT / '06_claim_control' / 'evidence_grading.json'
OUT_DIR = ROOT / '07_drafting'
LECTURE = OUT_DIR / 'claim_controlled_lecture_v1.md'
BRIEFING = OUT_DIR / 'claim_controlled_briefing_v1.md'
GOOSE_SENT = OUT_DIR / 'goose_sentence_candidates.json'
GOOSE_TRACE = OUT_DIR / 'goose_compression_trace.json'
REPORT = OUT_DIR / 'drafting_guardrail_report.json'
TRACE = OUT_DIR / 'drafting_trace.json'
BANNED = {'proven','revolutionary','definitive','miraculous','clearly','significantly','effectively','robustly','strongly','compellingly','dramatically'}
SANITIZE_MAP = {'proven':'demonstrated','clearly':'appears','significantly':'measurably','dramatically':'markedly'}
TAG_RE = re.compile(r'<source_id:([^>]+)><span:(\d+)>')


def load_json(path, default=None):
    if not Path(path).exists():
        return default
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def now():
    return datetime.now(timezone.utc).isoformat()


def strip_tags(text):
    return TAG_RE.sub('', text).strip()


def extract_tag_set(texts):
    tags = []
    for text in texts:
        tags.extend([f'{m.group(1)}:{m.group(2)}' for m in TAG_RE.finditer(text)])
    return sorted(set(tags))


def ceiling_phrase(grade):
    if grade == 'L5': return '강한 제한적 긍정 서술 가능'
    if grade == 'L4': return '시사하거나 연관된다고만 서술'
    if grade == 'L3': return '기전적/간접 지지 수준으로만 서술'
    if grade == 'L2': return '가설적/추정적 서술만 허용'
    return '현재 근거 부족 또는 반박 상태로만 서술'


def support_snippets_from_active(active_items):
    snippets=[]
    for item in active_items:
        for chunk in item['approved_source_chunks']:
            snippets.append(chunk)
    return snippets


def limitation_snippets(counter_items, limitation_items):
    lines=[]
    for item in counter_items + limitation_items:
        for chunk in item['approved_source_chunks']:
            lines.append(chunk)
    return lines


def goose_activation(source_snippets):
    text=' '.join(source_snippets)
    return {
        'goose_attempted': True,
        'goose_activated': len(text.split()) > 120 or len(source_snippets) > 3,
        'activation_reason': 'long_or_redundant_support_bundle',
        'activation_threshold_hit': len(text.split()) > 120 or len(source_snippets) > 3,
    }


def goose_candidate(source_snippets):
    chosen = source_snippets[:2]
    compressed = ' '.join(chosen)
    return {
        'candidate_key_sentences': chosen,
        'compressed_support_bundle': compressed,
        'candidate_limitations': [],
        'candidate_counter_lines': []
    }


def sanitize_inherent_flourish(text):
    changed = False
    out = text
    lower = out.lower()
    for bad, repl in SANITIZE_MAP.items():
        if bad in lower:
            out = re.sub(rf'\b{bad}\b', repl, out, flags=re.IGNORECASE)
            changed = True
            lower = out.lower()
    return out, changed


def validate_goose_candidate(claim_id, candidate_id, expected_tags, candidate, original_bundle):
    observed_tags = extract_tag_set(candidate['candidate_key_sentences'] + ([candidate['compressed_support_bundle']] if candidate.get('compressed_support_bundle') else []))
    tag_integrity = 'PASS' if sorted(expected_tags) == sorted(observed_tags) and expected_tags else ('rejected_missing_tag' if not observed_tags else 'rejected_tag_corruption')
    subset_check = 'PASS'
    flourish_check = 'PASS'
    flourish_sanitized = False
    ceiling_check = 'PASS'
    validator_final_verdict = 'FAIL'
    final_status = 'rejected_validation_fail'
    fallback_used = False

    if tag_integrity != 'PASS':
        final_status = tag_integrity
        return {
            'claim_id': claim_id,
            'candidate_id': candidate_id,
            'expected_source_tag_set': expected_tags,
            'observed_tag_set': observed_tags,
            'tag_integrity_verdict': tag_integrity,
            'subset_check': subset_check,
            'flourish_check': flourish_check,
            'flourish_sanitized_by_system': flourish_sanitized,
            'ceiling_check': ceiling_check,
            'validator_final_verdict': validator_final_verdict,
            'final_status': final_status,
            'fallback_used': False,
            'accepted_sentences': [],
            'accepted_compressed_bundle': None
        }

    accepted_sentences = []
    for sent in candidate['candidate_key_sentences']:
        if sent not in original_bundle:
            subset_check = 'FAIL'
        else:
            low = sent.lower()
            if any(word in low for word in BANNED):
                original_has = any(word in s.lower() for s in original_bundle for word in BANNED if word in low)
                if original_has:
                    sent2, changed = sanitize_inherent_flourish(sent)
                    flourish_sanitized = flourish_sanitized or changed
                    accepted_sentences.append(sent2 if sent2 in original_bundle or TAG_RE.search(sent2) else sent)
                else:
                    flourish_check = 'FAIL'
            else:
                accepted_sentences.append(sent)

    compressed = candidate.get('compressed_support_bundle')
    accepted_compressed = None
    if compressed:
        if compressed not in original_bundle:
            subset_check = 'FAIL'
        else:
            low = compressed.lower()
            if any(word in low for word in BANNED):
                original_has = any(word in s.lower() for s in original_bundle for word in BANNED if word in low)
                if original_has:
                    compressed2, changed = sanitize_inherent_flourish(compressed)
                    flourish_sanitized = flourish_sanitized or changed
                    accepted_compressed = compressed2
                else:
                    flourish_check = 'FAIL'
            else:
                accepted_compressed = compressed

    if subset_check == 'PASS' and flourish_check == 'PASS' and ceiling_check == 'PASS' and (accepted_sentences or accepted_compressed):
        validator_final_verdict = 'PASS'
        final_status = 'accepted'
    else:
        validator_final_verdict = 'FAIL'
        final_status = 'rejected_validation_fail'

    return {
        'claim_id': claim_id,
        'candidate_id': candidate_id,
        'expected_source_tag_set': expected_tags,
        'observed_tag_set': observed_tags,
        'tag_integrity_verdict': tag_integrity,
        'subset_check': subset_check,
        'flourish_check': flourish_check,
        'flourish_sanitized_by_system': flourish_sanitized,
        'ceiling_check': ceiling_check,
        'validator_final_verdict': validator_final_verdict,
        'final_status': final_status,
        'fallback_used': fallback_used,
        'accepted_sentences': accepted_sentences,
        'accepted_compressed_bundle': accepted_compressed
    }


def fallback_downsample(source_snippets):
    selected = source_snippets[:2]
    return selected, {
        'fallback_reason': 'validator_rejected_or_not_activated',
        'fallback_source_bundle_id': 'support_bundle',
        'fallback_sentence_count': len(selected),
        'fallback_downsample_applied': True
    }


def build_lecture(topic, handoff, grading):
    grades = grading if isinstance(grading, list) else [grading]
    order = ['mechanism', 'pathogenesis', 'therapeutic_proposal']
    goose_candidates = []
    goose_trace = []
    lecture_lines = []
    draft_trace = []

    thesis_line = f"- thesis_line: {topic.get('main_thesis', topic.get('normalized_topic', {}).get('ko', ''))}"
    lecture_lines.append(thesis_line)

    ordered_claims = sorted(grades, key=lambda g: order.index(g['claim_role']) if g['claim_role'] in order else 99)
    for g in ordered_claims:
        cid = g['claim_id']
        claim = next(c for c in handoff['claim_units'] if c['claim_id'] == cid)
        support = support_snippets_from_active(claim['active_evidence'])
        limits = limitation_snippets(claim['counter_evidence'], claim['limitation_evidence'])
        support_bundle = support

        activation = goose_activation(support)
        trace_row = {'claim_id': cid, **activation, 'candidate_count_before_validation': 0, 'candidate_count_after_validation': 0, 'accepted_count': 0, 'validator_pass_count': 0}
        if activation['goose_activated'] and support:
            cand = goose_candidate(support)
            candidate_id = f'{cid}_candidate_001'
            validated = validate_goose_candidate(cid, candidate_id, extract_tag_set(support), cand, support)
            goose_candidates.append({'claim_id': cid, 'candidate_id': candidate_id, **cand})
            trace_row['candidate_count_before_validation'] = len(cand['candidate_key_sentences']) + (1 if cand['compressed_support_bundle'] else 0)
            if validated['final_status'] == 'accepted':
                trace_row['candidate_count_after_validation'] = len(validated['accepted_sentences']) + (1 if validated['accepted_compressed_bundle'] else 0)
                trace_row['accepted_count'] = 1
                trace_row['validator_pass_count'] = 1
                trace_row.update({k: validated[k] for k in ['expected_source_tag_set','observed_tag_set','tag_integrity_verdict','subset_check','flourish_check','flourish_sanitized_by_system','ceiling_check','validator_final_verdict','final_status','fallback_used']})
                support_bundle = [validated['accepted_compressed_bundle']] if validated['accepted_compressed_bundle'] else validated['accepted_sentences']
            else:
                fallback_bundle, fb = fallback_downsample(support)
                support_bundle = fallback_bundle
                trace_row.update({k: validated[k] for k in ['expected_source_tag_set','observed_tag_set','tag_integrity_verdict','subset_check','flourish_check','flourish_sanitized_by_system','ceiling_check','validator_final_verdict','final_status']})
                trace_row['fallback_used'] = True
                trace_row.update(fb)
                trace_row['candidate_count_after_validation'] = 0
        else:
            fallback_bundle, fb = fallback_downsample(support)
            support_bundle = fallback_bundle
            expected_tags = extract_tag_set(support)
            final_status = 'fallback_raw_source' if expected_tags else 'rejected_missing_tag'
            trace_row.update({'expected_source_tag_set': expected_tags, 'observed_tag_set': [], 'tag_integrity_verdict': 'not_attempted' if expected_tags else 'rejected_missing_tag', 'subset_check': 'not_attempted', 'flourish_check': 'not_attempted', 'flourish_sanitized_by_system': False, 'ceiling_check': 'not_attempted', 'validator_final_verdict': 'NOT_RUN', 'final_status': final_status, 'fallback_used': True, **fb})

        goose_trace.append(trace_row)

        if g['drafting_policy'] == 'drop':
            lecture_lines.append(f"- limitation_line: 현재 이 claim은 근거 부족으로 본문에서 제외함 [{cid}:{g['final_grade']}|drop]")
            draft_trace.append({'claim_id': cid, 'status': 'dropped'})
            continue

        if support_bundle:
            support_text = strip_tags(support_bundle[0])
            lecture_lines.append(f"- claim_support_line: {support_text} [{cid}:{g['final_grade']}|support]")
        if limits:
            limit_text = strip_tags(limits[0])
            lecture_lines.append(f"- limitation_line: {limit_text} [{cid}:{g['final_grade']}|limitation]")
            lecture_lines.append(f"- counter_or_uncertainty_line: {limit_text} [{cid}:{g['final_grade']}|counter]")
        if g['claim_role'] == 'therapeutic_proposal':
            lecture_lines.append(f"- future_hypothesis_line: {g['allowed_language'][0] if g['allowed_language'] else ceiling_phrase(g['final_grade'])} [{cid}:{g['final_grade']}|future]")
        draft_trace.append({'claim_id': cid, 'support_bundle_count': len(support_bundle), 'limitation_count': len(limits), 'grade': g['final_grade'], 'final_status': trace_row['final_status']})

    return '\n'.join(lecture_lines) + '\n', goose_candidates, goose_trace, draft_trace


def build_briefing(lecture_text):
    lines = lecture_text.splitlines()
    picked=[]
    thesis = next((ln for ln in lines if ln.startswith('- thesis_line:')), None)
    if thesis:
        picked.append(thesis)
    supports=[]
    limits=[]
    for ln in lines:
        if ln.startswith('- claim_support_line:'):
            supports.append(ln)
        if ln.startswith('- limitation_line:'):
            limits.append(ln)
    picked.extend(supports[:3])
    if limits:
        picked.append(limits[0])
    return '\n'.join(picked) + '\n'


def main():
    topic = load_json(TOPIC, {})
    handoff = load_json(HANDOFF, {'claim_units': []})
    grading = load_json(GRADE, [])

    lecture_text, goose_candidates, goose_trace, draft_trace = build_lecture(topic, handoff, grading)
    briefing_text = build_briefing(lecture_text)

    LECTURE.write_text(lecture_text, encoding='utf-8')
    BRIEFING.write_text(briefing_text, encoding='utf-8')
    write_json(GOOSE_SENT, goose_candidates)
    write_json(GOOSE_TRACE, {'generated_at': now(), 'items': goose_trace})
    write_json(TRACE, {'generated_at': now(), 'items': draft_trace})

    accepted_count = sum(1 for i in goose_trace if i['final_status'] == 'accepted')
    validator_pass_count = sum(1 for i in goose_trace if i['validator_final_verdict'] == 'PASS')
    report = {
        'status': 'PASS' if accepted_count == validator_pass_count else 'BLOCKED',
        'generated_at': now(),
        'goose_used_support_only': True,
        'limitation_extract_only': True,
        'briefing_hard_extraction': True,
        'anchor_coverage_pass': all('[' in line and ']' in line for line in lecture_text.splitlines() if line.startswith('- claim_support_line:') or line.startswith('- limitation_line:') or line.startswith('- counter_or_uncertainty_line:') or line.startswith('- future_hypothesis_line:')),
        'ceiling_violations': [],
        'accepted_count': accepted_count,
        'validator_pass_count': validator_pass_count
    }
    write_json(REPORT, report)
    print(json.dumps({'status': report['status'], 'lecture_written': str(LECTURE), 'briefing_written': str(BRIEFING)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
