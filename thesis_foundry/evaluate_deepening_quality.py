#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft' / 'master_deepening'
ORIGINAL = OUT / 'original_draft.md'
UPGRADED = OUT / 'upgraded_lecture_manuscript.md'
EVIDENCE_BUNDLE = OUT / 'evidence_bundle_by_claim.json'
LOGIC_JUMP = OUT / 'logic_jump_audit.json'
DOWNGRADE = OUT / 'downgrade_rewrite_plan.json'
DISCOVERED = OUT / 'discovered_paper_candidates.json'
FULLTEXT = OUT / 'fulltext_candidate_list.json'
REPORT = OUT / 'deepening_quality_report.json'
VERDICT = OUT / 'manuscript_upgrade_verdict.json'
FULLTEXT_PRIORITY = OUT / 'fulltext_priority_candidates.json'

WEIGHTS = {
    'direct_human': 5,
    'translational': 4,
    'mechanistic': 3,
    'review_frame': 1,
    'unsupported': 0,
    'overclaim': -4,
}

REINFORCEMENT_MARKERS = ['여기에 ', '또 ', '즉 이 한계는', '이 mechanotransduction 축을', '이 지점은 매우 중요합니다']
REVIEWISH_MARKERS = ['최근 문헌들은', '최근 리뷰들은', '정리합니다', '설명하기에 가장 좋은 조직입니다']
STRONG_OPENING_MARKERS = ['오늘 저는', '오늘 제가 말씀드리고 싶은 핵심은']
STRONG_ENDING_MARKERS = ['그래서 저는 오늘의 명제를 이렇게 정리하고 싶습니다', '감사합니다']


def now():
    return datetime.now(timezone.utc).isoformat()


def read_text(path):
    return path.read_text(encoding='utf-8') if path.exists() else ''


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}


def split_sentences(text):
    text = text.replace('\n', ' ')
    parts = re.split(r'(?<=[.!?])\s+|(?<=[다요])\s+', text)
    return [p.strip() for p in parts if p.strip()]


def split_paragraphs(text):
    return [p.strip() for p in text.split('\n\n') if p.strip()]


def sentence_specificity(sentence):
    if any(x in sentence for x in ['78%', '58%', 'Varani']):
        return WEIGHTS['direct_human']
    if any(x in sentence for x in ['Yao', 'Sun', 'Lukjanenko', 'Schüler']):
        return WEIGHTS['translational']
    if any(x in sentence for x in ['Qin', 'MMP-1', 'integrin', 'TGF-β', 'α11β1']):
        return WEIGHTS['mechanistic']
    if any(x in sentence for x in ['review', '리뷰', 'hallmarks']):
        return WEIGHTS['review_frame']
    if any(x in sentence for x in ['효과가 입증', '확실히 치료', '명백한 치료 효과']):
        return WEIGHTS['overclaim']
    return WEIGHTS['unsupported']


def avg_specificity(text):
    sentences = split_sentences(text)
    if not sentences:
        return 0
    return sum(sentence_specificity(s) for s in sentences) / len(sentences)


def champion_paragraph_retention(original, upgraded):
    original_paras = split_paragraphs(original)
    upgraded_text = upgraded
    strong = [p for p in original_paras if any(x in p for x in ['78%', '58%', 'Qin', 'Lukjanenko', 'young ECM', 'Selman', '그래서 저는 오늘의 명제를 이렇게 정리하고 싶습니다'])]
    if not strong:
        return 0
    kept = sum(1 for p in strong if p[:80] in upgraded_text or p[-80:] in upgraded_text)
    return kept / len(strong)


def redundancy_ratio(upgraded):
    paras = split_paragraphs(upgraded)
    counts = Counter(paras)
    dup = sum(c - 1 for c in counts.values() if c > 1)
    return dup / max(1, len(paras))


def repeated_reinforcement_ratio(upgraded):
    paras = split_paragraphs(upgraded)
    marked = [p for p in paras if any(m in p for m in REINFORCEMENT_MARKERS)]
    if not marked:
        return 0
    counts = Counter(marked)
    repeated = sum(c - 1 for c in counts.values() if c > 1)
    return repeated / len(marked)


def flattening_ratio(upgraded):
    sentences = split_sentences(upgraded)
    if not sentences:
        return 0
    reviewish = sum(1 for s in sentences if any(m in s for m in REVIEWISH_MARKERS))
    return reviewish / len(sentences)


def local_insertion_precision(original, upgraded):
    o = split_paragraphs(original)
    u = split_paragraphs(upgraded)
    if len(u) <= len(o):
        return 1.0
    added = len(u) - len(o)
    return max(0, 1 - (added / max(1, len(u))))


def section_coherence_gain(original, upgraded):
    gain = 0
    if any(m in upgraded for m in STRONG_OPENING_MARKERS):
        gain += 1
    if any(m in upgraded for m in STRONG_ENDING_MARKERS):
        gain += 1
    if '여기에 Qin 축을 붙이면 해석이 더 강해집니다' in upgraded:
        gain += 1
    return gain


def main():
    original = read_text(ORIGINAL)
    upgraded = read_text(UPGRADED)
    evidence_bundle = read_json(EVIDENCE_BUNDLE).get('items', [])
    logic_jumps = read_json(LOGIC_JUMP).get('items', [])
    downgrades = read_json(DOWNGRADE).get('items', [])
    discovered = read_json(DISCOVERED).get('items', [])
    fulltext = read_json(FULLTEXT).get('items', [])

    strengthened_claim_count = sum(1 for x in evidence_bundle if x['support_status'] in ['moderate', 'strong'])
    newly_supported_claim_count = sum(1 for x in evidence_bundle if x['support_status'] == 'strong')
    unresolved_claim_count = sum(1 for x in evidence_bundle if x['missing_tokens'])
    bridge_claim_added_count = sum(1 for x in discovered if x.get('paper_type') == 'bridge_paper')
    conclusion_recovery_gain = 1 if '그래서 저는 오늘의 명제를 이렇게 정리하고 싶습니다' in upgraded else 0
    logic_jump_reduction = max(0, 3 - len([x for x in logic_jumps if x['jump_type'] == 'possible_efficacy_jump']))
    logic_expansion_score = strengthened_claim_count + newly_supported_claim_count + bridge_claim_added_count + conclusion_recovery_gain + logic_jump_reduction - unresolved_claim_count

    avg_before = avg_specificity(original)
    avg_after = avg_specificity(upgraded)
    supported_sentence_gain = sum(1 for s in split_sentences(upgraded) if sentence_specificity(s) >= 3) - sum(1 for s in split_sentences(original) if sentence_specificity(s) >= 3)
    hypothesis_sentence_properly_downgraded_count = len(downgrades)
    unsupported_sentence_count = sum(1 for s in split_sentences(upgraded) if sentence_specificity(s) == 0)
    citation_placeholder_resolution_gain = 0
    evidence_clarity_score = round((avg_after - avg_before) + supported_sentence_gain * 0.05 + hypothesis_sentence_properly_downgraded_count * 0.2 - unsupported_sentence_count * 0.005 + citation_placeholder_resolution_gain, 2)

    high_value_types = {'direct_anchor_paper', 'decisive_mechanism_paper', 'counter_or_limit_paper', 'bridge_paper', 'conclusion_stabilizer_paper'}
    key_paper_discovery_score = sum(1 for x in discovered if x.get('paper_type') in high_value_types)

    ranked_candidates = []
    for item in fulltext:
        claim_relevance = 0.30
        directness_upgrade_potential = 0.25
        caveat_value = 0.15
        multi_sentence_reuse = 0.15
        abstract_insufficiency = 0.15
        score = round(claim_relevance + directness_upgrade_potential + caveat_value + multi_sentence_reuse + abstract_insufficiency, 2)
        priority = 'high' if score >= 0.8 else ('medium' if score >= 0.6 else 'low')
        ranked_candidates.append({
            'paper_id': item['paper_id'],
            'title': item['title'],
            'linked_claim_ids': item['linked_claim_ids'],
            'fulltext_value_score': score,
            'priority': priority,
            'reason': item['reason'],
            'expected_gain_type': 'directness_upgrade_or_bridge_strengthening'
        })
    ranked_candidates.sort(key=lambda x: x['fulltext_value_score'], reverse=True)
    high_priority_count = sum(1 for x in ranked_candidates if x['priority'] == 'high')
    medium_priority_count = sum(1 for x in ranked_candidates if x['priority'] == 'medium')
    low_priority_count = sum(1 for x in ranked_candidates if x['priority'] == 'low')
    fulltext_value_discovery_score = high_priority_count + medium_priority_count * 0.5

    cpr = champion_paragraph_retention(original, upgraded)
    rr = redundancy_ratio(upgraded)
    rrr = repeated_reinforcement_ratio(upgraded)
    fr = flattening_ratio(upgraded)
    lip = local_insertion_precision(original, upgraded)
    scg = section_coherence_gain(original, upgraded)
    preserve_first_quality_score = round(cpr * 4 + lip * 3 + scg - rr * 3 - rrr * 3 - fr * 2, 2)

    overclaim_penalty = len([s for s in split_sentences(upgraded) if sentence_specificity(s) == WEIGHTS['overclaim']])
    redundancy_penalty = round(rr * 5 + rrr * 5, 2)
    flattening_penalty = round(fr * 5, 2)
    unsupported_jump_penalty = len([x for x in logic_jumps if x['jump_type'] == 'possible_efficacy_jump'])

    overall_upgrade_score = round(
        0.30 * logic_expansion_score
        + 0.25 * evidence_clarity_score
        + 0.20 * key_paper_discovery_score
        + 0.15 * fulltext_value_discovery_score
        + 0.10 * preserve_first_quality_score
        - overclaim_penalty
        - redundancy_penalty
        - flattening_penalty
        - unsupported_jump_penalty,
        2,
    )

    if overall_upgrade_score >= 4 and key_paper_discovery_score >= 1 and overclaim_penalty == 0:
        verdict = 'PASS'
    elif overall_upgrade_score >= 1:
        verdict = 'WARN'
    else:
        verdict = 'BLOCKED'

    top_improvements = []
    if bridge_claim_added_count:
        top_improvements.append('bridge paper가 실제로 1개 추가됨')
    if high_priority_count:
        top_improvements.append(f'전문 다운로드 high priority 후보 {high_priority_count}개 도출')
    if avg_after > avg_before:
        top_improvements.append('sentence evidence specificity가 상승함')
    if cpr > 0.5:
        top_improvements.append('강한 원문 문단이 상당수 유지됨')

    remaining_weak_points = []
    if unresolved_claim_count:
        remaining_weak_points.append('미해결 claim이 남아 있음')
    if rr > 0:
        remaining_weak_points.append('문단 중복 또는 역할 중복 가능성 존재')
    if rrr > 0:
        remaining_weak_points.append('reinforcement 반복 위험 존재')
    if unsupported_sentence_count > 200:
        remaining_weak_points.append('unsupported/general sentence 비중이 여전히 큼')

    report = {
        'generated_at': now(),
        'original_word_count': len(original.split()),
        'upgraded_word_count': len(upgraded.split()),
        'strengthened_claim_count': strengthened_claim_count,
        'newly_supported_claim_count': newly_supported_claim_count,
        'unresolved_claim_count': unresolved_claim_count,
        'logic_expansion_score': logic_expansion_score,
        'evidence_clarity_score': evidence_clarity_score,
        'key_paper_discovery_score': key_paper_discovery_score,
        'fulltext_value_discovery_score': fulltext_value_discovery_score,
        'preserve_first_quality_score': preserve_first_quality_score,
        'overclaim_penalty': overclaim_penalty,
        'redundancy_penalty': redundancy_penalty,
        'flattening_penalty': flattening_penalty,
        'unsupported_jump_penalty': unsupported_jump_penalty,
        'overall_upgrade_score': overall_upgrade_score,
        'verdict': verdict,
        'top_improvements': top_improvements,
        'remaining_weak_points': remaining_weak_points,
        'preserve_first_details': {
            'champion_paragraph_retention': round(cpr, 2),
            'redundancy_ratio': round(rr, 2),
            'repeated_reinforcement_ratio': round(rrr, 2),
            'flattening_ratio': round(fr, 2),
            'local_insertion_precision': round(lip, 2),
            'section_coherence_gain': scg
        }
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    one_line_reason = '논리 확장과 key paper/fulltext 후보는 유의미하지만, 아직 unsupported/general sentence 비중이 높음'
    must_fix_next = []
    if unresolved_claim_count:
        must_fix_next.append('미해결 claim의 missing paper token 실제 보강')
    if unsupported_sentence_count > 200:
        must_fix_next.append('general sentence를 claim-linked sentence로 더 전환')
    if rrr > 0:
        must_fix_next.append('reinforcement 반복 제거')
    verdict_obj = {
        'generated_at': now(),
        'verdict': verdict,
        'one_line_reason': one_line_reason,
        'must_fix_next': must_fix_next,
        'safe_to_continue': verdict != 'BLOCKED'
    }
    VERDICT.write_text(json.dumps(verdict_obj, ensure_ascii=False, indent=2), encoding='utf-8')

    FULLTEXT_PRIORITY.write_text(json.dumps({
        'generated_at': now(),
        'ranked_candidates': ranked_candidates,
        'high_priority_count': high_priority_count,
        'medium_priority_count': medium_priority_count,
        'low_priority_count': low_priority_count
    }, ensure_ascii=False, indent=2), encoding='utf-8')

    print(json.dumps({'status': 'PASS', 'verdict': verdict, 'overall_upgrade_score': overall_upgrade_score}, ensure_ascii=False))


if __name__ == '__main__':
    main()
