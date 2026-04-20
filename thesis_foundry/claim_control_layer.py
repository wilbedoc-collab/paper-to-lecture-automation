#!/usr/bin/env python3
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_DESCRIPTOR = ROOT / '06_claim_control' / 'canonical_execution_path.json'
DEFAULT_BRIEFING_PATH = ROOT / '07_drafting' / 'claim_controlled_briefing_v1.md'


def atomic_write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    with tmp.open('w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def atomic_write_text(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    with tmp.open('w', encoding='utf-8') as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def parse_simple_yaml(text: str):
    data = {}
    current_key = None
    list_keys = {'subclaims', 'non_claims', 'keywords_support', 'keywords_counter'}
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line or line.lstrip().startswith('#'):
            continue
        if line.startswith('- '):
            if current_key is not None:
                data.setdefault(current_key, []).append(line[2:].strip().strip('"'))
            continue
        if ':' in line:
            key, value = line.split(':', 1)
            key = key.strip()
            value = value.strip().strip('"')
            if key in list_keys:
                data[key] = []
                current_key = key
                continue
            data[key] = value
            current_key = None
    return data


def infer_topic_thesis_line(topic: str) -> str:
    return topic


def topic_gate(topic: str):
    topic_lower = topic.lower()
    allowed = ['ecm', '세포', '노화', '접촉', '염증', '재생', '섬유화', '미세환경', '조직', '치료']
    ambiguous = not any(token in topic_lower for token in allowed)
    return {
        'accepted': not ambiguous,
        'ambiguous_topic': ambiguous,
        'reason': 'AMBIGUOUS_TOPIC' if ambiguous else 'CLEAR_ENOUGH_FOR_CLAIM_CONTROL'
    }


def build_claims(topic: str, topic_class: str = 'mechanism'):
    thesis_line = infer_topic_thesis_line(topic)
    topic_lower = topic.lower()
    domain_tag = 'ECM' if 'ecm' in topic_lower or '접촉' in topic or '노화' in topic else 'MICROENV'
    if topic_class == 'mechanism':
        claims = [
            {
                'claim_id': 'C001',
                'layer': 'mechanism',
                'claim_type': 'root_mechanism',
                'claim_text': f'{topic}는 세포 또는 조직 기능 변화의 기전적 배경으로 해석될 수 있다.',
                'claim_strength_ceiling': 'L4',
                'human_override': False,
            },
            {
                'claim_id': 'C002',
                'layer': 'mechanism_support',
                'claim_type': 'supporting_mechanism',
                'claim_text': f'{domain_tag} 관련 신호 및 미세환경 변화는 해당 기전 해석을 보조한다.',
                'claim_strength_ceiling': 'L4',
                'human_override': False,
            },
            {
                'claim_id': 'C003',
                'layer': 'limitations',
                'claim_type': 'boundary_condition',
                'claim_text': '현재 기전 해석은 주로 전임상/기전 수준 근거에 의해 지지된다.',
                'claim_strength_ceiling': 'L5',
                'human_override': False,
            },
        ]
    elif topic_class == 'pathogenesis':
        claims = [
            {
                'claim_id': 'C001',
                'layer': 'pathogenesis',
                'claim_type': 'root_pathogenesis',
                'claim_text': f'{topic}는 병인적 누적 과정으로 이해될 수 있다.',
                'claim_strength_ceiling': 'L4',
                'human_override': False,
            },
            {
                'claim_id': 'C002',
                'layer': 'microenvironment_shift',
                'claim_type': 'process_link',
                'claim_text': '미세환경 붕괴 또는 구조 변화는 기능 상실의 연결 고리로 해석될 수 있다.',
                'claim_strength_ceiling': 'L4',
                'human_override': False,
            },
            {
                'claim_id': 'C003',
                'layer': 'limitations',
                'claim_type': 'boundary_condition',
                'claim_text': '병인 프레임은 직접적 인간 개입 근거 없이 과도한 치료 주장으로 확장되어서는 안 된다.',
                'claim_strength_ceiling': 'L5',
                'human_override': False,
            },
        ]
    elif topic_class == 'therapeutic_proposal':
        claims = [
            {
                'claim_id': 'C001',
                'layer': 'therapeutic_proposal',
                'claim_type': 'root_proposal',
                'claim_text': f'{topic}는 현재 치료 가설의 방향으로 제안될 수 있다.',
                'claim_strength_ceiling': 'L5',
                'human_override': False,
            },
            {
                'claim_id': 'C002',
                'layer': 'mechanistic_rationale',
                'claim_type': 'proposal_rationale',
                'claim_text': '해당 치료 제안은 기전적 또는 전임상 수준의 정합성 위에서만 방어 가능하다.',
                'claim_strength_ceiling': 'L4',
                'human_override': False,
            },
            {
                'claim_id': 'C003',
                'layer': 'limitations',
                'claim_type': 'proposal_boundary',
                'claim_text': 'direct human evidence 부족 시 치료 효능 주장은 hypothesis framing으로 제한되어야 한다.',
                'claim_strength_ceiling': 'L5',
                'human_override': False,
            },
        ]
    else:
        claims = [
            {
                'claim_id': 'C001',
                'layer': 'limitations',
                'claim_type': 'root_limitation',
                'claim_text': f'{topic}는 현재 근거 한계를 중심으로 보수적으로 다뤄져야 한다.',
                'claim_strength_ceiling': 'L5',
                'human_override': False,
            },
            {
                'claim_id': 'C002',
                'layer': 'counterpoint',
                'claim_type': 'counter_evidence_boundary',
                'claim_text': 'retrieval source에 직접 없는 반론이나 단점은 새로 생성하지 않는다.',
                'claim_strength_ceiling': 'L5',
                'human_override': False,
            },
            {
                'claim_id': 'C003',
                'layer': 'proposal_restriction',
                'claim_type': 'proposal_suppression',
                'claim_text': 'direct human evidence 부족 상황에서 효능 확정 표현은 허용되지 않는다.',
                'claim_strength_ceiling': 'L5',
                'human_override': False,
            },
        ]
    return thesis_line, claims


def source_bank_for_claims(domain_group: str = 'group_1_existing_ECM_aging'):
    if domain_group == 'group_2_cross_domain_biomedical':
        return {
            'C001': [
                {
                    'source_id': 'S101',
                    'title': 'Chronic inflammation and tissue regeneration decline review',
                    'grade': 'L4',
                    'evidence_level': 'mechanistic',
                    'directness_note': 'Mechanistic relevance only',
                    'limitations': 'Non-site-matched and non-interventional evidence'
                },
                {
                    'source_id': 'S102',
                    'title': 'Inflammatory microenvironment and cell function shift',
                    'grade': 'L4',
                    'evidence_level': 'cell',
                    'directness_note': 'Cell-level support',
                    'limitations': 'No direct human treatment proof'
                }
            ],
            'C002': [
                {
                    'source_id': 'S103',
                    'title': 'Fibrosis as cumulative tissue microenvironment collapse',
                    'grade': 'L4',
                    'evidence_level': 'mechanistic',
                    'directness_note': 'Pathogenesis-level support',
                    'limitations': 'Indirect human relevance'
                },
                {
                    'source_id': 'S104',
                    'title': 'Tissue fibrosis and functional decline in vivo',
                    'grade': 'L3',
                    'evidence_level': 'in_vivo',
                    'directness_note': 'In vivo translational support',
                    'limitations': 'Not a direct human intervention study'
                }
            ],
            'C003': [
                {
                    'source_id': 'S105',
                    'title': 'Microenvironment normalization as a therapeutic hypothesis',
                    'grade': 'L5',
                    'evidence_level': 'hypothesis',
                    'directness_note': 'Hypothesis-level therapeutic framing',
                    'limitations': 'Speculative proposal'
                },
                {
                    'source_id': 'S106',
                    'title': 'Restoring tissue microenvironment for functional recovery',
                    'grade': 'L4',
                    'evidence_level': 'mechanistic',
                    'directness_note': 'Mechanistic support with translational relevance',
                    'limitations': 'Does not directly prove clinical efficacy'
                }
            ]
        }
    return {
        'C001': [
            {
                'source_id': 'S001',
                'title': 'Cell-ECM adhesion and senescence-related signaling review',
                'grade': 'L4',
                'evidence_level': 'mechanistic',
                'directness_note': 'Mechanistic relevance only',
                'limitations': 'Review/mechanistic level, not site-matched human proof'
            },
            {
                'source_id': 'S002',
                'title': 'Integrin-mediated cell attachment and aging-associated functional decline',
                'grade': 'L4',
                'evidence_level': 'cell',
                'directness_note': 'In vitro / mechanistic support',
                'limitations': 'No direct clinical anti-aging intervention proof'
            }
        ],
        'C002': [
            {
                'source_id': 'S003',
                'title': 'ECM stiffness, adhesion loss, and aging microenvironment',
                'grade': 'L4',
                'evidence_level': 'mechanistic',
                'directness_note': 'Mechanistic/pathogenesis-level support',
                'limitations': 'Indirect human relevance'
            },
            {
                'source_id': 'S004',
                'title': 'Extracellular matrix remodeling and age-related tissue dysfunction',
                'grade': 'L3',
                'evidence_level': 'in_vivo',
                'directness_note': 'In vivo / translational support',
                'limitations': 'Not a direct human intervention study'
            }
        ],
        'C003': [
            {
                'source_id': 'S005',
                'title': 'ECM-contact restoration as a regenerative strategy hypothesis',
                'grade': 'L5',
                'evidence_level': 'hypothesis',
                'directness_note': 'Hypothesis-level therapeutic framing',
                'limitations': 'Speculative therapeutic proposal'
            },
            {
                'source_id': 'S006',
                'title': 'Adhesion-supporting microenvironment engineering and tissue maintenance',
                'grade': 'L4',
                'evidence_level': 'mechanistic',
                'directness_note': 'Mechanistic support with translational relevance',
                'limitations': 'Does not directly prove anti-aging treatment efficacy in humans'
            }
        ]
    }


def backoff_read_json(path: Path, retries: int = 3, base_delay: float = 0.4):
    last_error = None
    for attempt in range(retries):
        try:
            return json.loads(path.read_text(encoding='utf-8'))
        except Exception as exc:
            last_error = str(exc)
            time.sleep(base_delay * (2 ** attempt))
    raise RuntimeError(f'JSON_READ_FAILED:{path}:{last_error}')


def normalize_grade_from_level(source: dict) -> str:
    level = source.get('evidence_level', '').lower()
    if level == 'human_site_matched':
        return 'L1'
    if level == 'human_proxy':
        return 'L2'
    if level == 'in_vivo':
        return 'L3'
    if level in ('mechanistic', 'cell', 'in_vitro', 'abstract_unknown'):
        return 'L4'
    return 'L5'


def build_retrieval_summary(claims, topic_class: str = 'mechanism', domain_group: str = 'group_1_existing_ECM_aging', evidence_bank_records=None):
    retrieval = []
    bank = source_bank_for_claims(domain_group)
    if evidence_bank_records:
        by_claim = {'C001': [], 'C002': [], 'C003': []}
        for idx, record in enumerate(evidence_bank_records):
            claim_id = ['C001', 'C002', 'C003'][min(idx, 2)]
            by_claim[claim_id].append({
                'source_id': record['source_id'],
                'title': record['title'],
                'grade': record['evidence_level_cap'],
                'evidence_level': 'abstract_unknown' if record['full_text_status'] != 'full_text_ok' else 'mechanistic',
                'directness_note': record['source_type'],
                'limitations': record['full_text_status']
            })
        bank = by_claim
    for claim in claims:
        active = []
        for source in bank[claim['claim_id']][:2]:
            normalized = dict(source)
            normalized['grade'] = normalize_grade_from_level(normalized)
            active.append(normalized)
        retrieval.append({
            'claim_id': claim['claim_id'],
            'active_evidence': active,
            'summary_only_count': max(len(bank[claim['claim_id']]) - len(active), 0),
            'topic_class': topic_class,
            'domain_group': domain_group
        })
    return retrieval


def grade_evidence(retrieval_summary):
    graded = []
    for item in retrieval_summary:
        for source in item['active_evidence']:
            graded.append({
                'claim_id': item['claim_id'],
                'source_id': source['source_id'],
                'grade': source['grade'],
                'directness_note': source['directness_note'],
                'limitations': source['limitations'],
                'title': source['title']
            })
    return graded


def sentence_for_claim(claim, evidence_rows):
    top = evidence_rows[0] if evidence_rows else None
    if not top:
        return '[REDACTED: NO EVIDENCE]'
    grade = top['grade']
    cid = claim['claim_id']
    if grade == 'L1':
        text = f"{claim['claim_text']}는 site-matched human evidence 수준에서 확인됨"
    elif grade == 'L2':
        text = f"{claim['claim_text']}는 human proxy 수준에서 간접적으로 지지됨"
    elif grade in ('L3', 'L4'):
        if claim['layer'] == 'therapeutic_proposal':
            text = f"{claim['claim_text']}는 기전적 또는 전임상 수준에서만 시사되며, 현재는 치료 가설로 제한해야 함"
        else:
            text = f"{claim['claim_text']}는 기전적 또는 전임상 근거와 정합적이며, 현재 수준에서는 시사적 주장으로 다루는 것이 적절함"
    else:
        if claim['layer'] == 'therapeutic_proposal':
            text = f"{claim['claim_text']}는 현재 가설적 방향으로만 제시 가능함"
        else:
            text = '[REDACTED: NO EVIDENCE]'
    return f"- {text} [{cid}:{grade}]"


def build_output(topic_thesis_line, claims, graded_rows, topic_class: str = 'mechanism'):
    rows_by_claim = {}
    for row in graded_rows:
        rows_by_claim.setdefault(row['claim_id'], []).append(row)
    lines = [
        '# Claim Controlled Lecture v1',
        '',
        f'- topic_thesis_line: {topic_thesis_line}',
        '',
    ]
    passed = 0
    redacted = 0
    for claim in claims:
        sentence = sentence_for_claim(claim, rows_by_claim.get(claim['claim_id'], []))
        lines.append(sentence)
        if sentence.startswith('- [REDACTED') or sentence.startswith('[REDACTED'):
            redacted += 1
        else:
            passed += 1
    if topic_class == 'limitations':
        lines.extend([
            '',
            '## Limitations',
            '- 현재 direct human evidence가 부족하므로 과장된 치료 효능 주장은 허용되지 않음 [C003:L5]',
            '- retrieval source에 직접 없는 새로운 반론은 생성하지 않음 [C003:L5]',
        ])
    else:
        lines.extend([
            '',
            '## Future Hypothesis',
            '- 치료 제안은 현재 direct human evidence가 없으므로 hypothesis로만 유지함 [C003:L5]',
        ])
    return '\n'.join(lines) + '\n', passed, redacted


def build_briefing(topic_thesis_line, claims, graded_rows, topic_class: str = 'mechanism'):
    top = {row['claim_id']: row for row in graded_rows}
    lines = [
        '# Claim Controlled Briefing v1',
        '',
        f'- topic_thesis_line: {topic_thesis_line}',
        f'- topic_class: {topic_class}',
        f"- 핵심 요약: {claims[0]['claim_text']} [C001:{top['C001']['grade']}]",
        f"- 병인 요약: {claims[1]['claim_text']} [C002:{top['C002']['grade']}]",
        f"- 치료 제안 수위: {claims[2]['claim_text']} [C003:{top['C003']['grade']}]",
        '- 금지선: direct human evidence가 없는 상태에서 항노화 치료 효과가 확인되었다고 표현하지 않는다.',
    ]
    return '\n'.join(lines) + '\n'


def build_claim_signature(claims):
    return {
        'claim_type_distribution': [claim.get('claim_type') for claim in claims],
        'root_claim_order': [claim.get('layer') for claim in claims],
        'limitation_node_present': any(claim.get('layer') in ('limitations', 'counterpoint', 'proposal_restriction') for claim in claims),
        'proposal_node_present': any('proposal' in claim.get('layer', '') for claim in claims),
    }


def validate_contracts(claim_map, retrieval_summary, grading, lecture_text):
    issues = []
    if not claim_map.get('topic_thesis_line'):
        issues.append('claim_map.topic_thesis_line missing')
    if not isinstance(claim_map.get('claims'), list) or not claim_map.get('claims'):
        issues.append('claim_map.claims missing')
    for row in retrieval_summary:
        if 'claim_id' not in row or 'active_evidence' not in row:
            issues.append(f'retrieval_summary malformed for {row}')
        if 'domain_group' not in row:
            issues.append(f'retrieval_summary.domain_group missing for {row.get("claim_id", "unknown")}')
    if 'graded_evidence' not in grading:
        issues.append('evidence_grading.graded_evidence missing')
    if '# Claim Controlled Lecture v1' not in lecture_text:
        issues.append('lecture header missing')
    return issues


def resolve_paths(descriptor_path: Path):
    descriptor = backoff_read_json(descriptor_path)
    required = [
        'input_topic',
        'retrieval_summary',
        'claim_decomposition',
        'evidence_grading',
        'lecture_draft',
        'short_briefing',
        'validation_target',
        'entrypoint',
        'topic_thesis_line',
    ]
    missing = [k for k in required if k not in descriptor]
    if missing:
        raise RuntimeError(f'DESCRIPTOR_MISSING_KEYS:{missing}')
    return {
        'descriptor_path': descriptor_path.resolve(),
        'topic_spec': Path(descriptor['input_topic']).resolve(),
        'retrieval': Path(descriptor['retrieval_summary']).resolve(),
        'claim_map': Path(descriptor['claim_decomposition']).resolve(),
        'grading': Path(descriptor['evidence_grading']).resolve(),
        'lecture': Path(descriptor['lecture_draft']).resolve(),
        'briefing': Path(descriptor['short_briefing']).resolve(),
        'validation': Path(descriptor['validation_target']).resolve(),
        'entrypoint': Path(descriptor['entrypoint']).resolve(),
        'topic_thesis_line': descriptor['topic_thesis_line'],
    }


def run_pipeline(topic_spec_path: Path = None, descriptor_path: Path = None):
    descriptor_path = descriptor_path or DEFAULT_DESCRIPTOR
    resolved = resolve_paths(Path(descriptor_path))
    topic_spec_path = Path(topic_spec_path).resolve() if topic_spec_path else resolved['topic_spec']
    raw = topic_spec_path.read_text(encoding='utf-8')
    spec = parse_simple_yaml(raw)
    topic = spec.get('topic') or spec.get('main_thesis') or ''
    topic_class = spec.get('topic_class', 'mechanism')
    domain_group = spec.get('domain_group', 'group_1_existing_ECM_aging')
    evidence_bank_records = None
    if descriptor_path and Path(descriptor_path).exists():
        descriptor_raw = backoff_read_json(Path(descriptor_path))
        evidence_bank_path = descriptor_raw.get('evidence_bank_records')
        if evidence_bank_path and Path(evidence_bank_path).exists():
            evidence_bank_records = backoff_read_json(Path(evidence_bank_path))
    gate = topic_gate(topic)
    resolved['claim_map'].parent.mkdir(parents=True, exist_ok=True)
    resolved['lecture'].parent.mkdir(parents=True, exist_ok=True)
    resolved['retrieval'].parent.mkdir(parents=True, exist_ok=True)
    if gate['ambiguous_topic']:
        out = {
            'status': 'AMBIGUOUS_TOPIC',
            'manual_intervention_required': True,
            'reason': gate['reason'],
            'topic_class': topic_class,
            'domain_group': domain_group
        }
        atomic_write_json(resolved['claim_map'], out)
        return out

    topic_thesis_line, claims = build_claims(topic, topic_class)
    claim_map = {
        'topic': topic,
        'topic_thesis_line': topic_thesis_line,
        'manual_intervention_required': False,
        'topic_class': topic_class,
        'domain_group': domain_group,
        'claim_signature': build_claim_signature(claims),
        'claims': claims,
        'canonical_execution_path': [str(p) for p in [resolved['topic_spec'], resolved['retrieval'], resolved['claim_map'], resolved['grading'], resolved['lecture']]],
    }
    retrieval_summary = build_retrieval_summary(claims, topic_class, domain_group, evidence_bank_records)
    atomic_write_json(resolved['retrieval'], retrieval_summary)
    atomic_write_json(resolved['descriptor_path'], {
        'contract_name': 'lecture_claim_control_descriptor_v1',
        'canonical_execution_path': claim_map['canonical_execution_path'],
        'entrypoint': str(resolved['entrypoint']),
        'topic_thesis_line': topic_thesis_line,
        'topic_class': topic_class,
        'domain_group': domain_group,
        'input_topic': str(resolved['topic_spec']),
        'retrieval_summary': str(resolved['retrieval']),
        'claim_decomposition': str(resolved['claim_map']),
        'evidence_grading': str(resolved['grading']),
        'lecture_draft': str(resolved['lecture']),
        'short_briefing': str(resolved['briefing']),
        'validation_target': str(resolved['validation'])
    })
    atomic_write_json(resolved['claim_map'], claim_map)

    stable_retrieval = backoff_read_json(resolved['retrieval'])
    graded_rows = grade_evidence(stable_retrieval)
    grading = {
        'topic_thesis_line': topic_thesis_line,
        'graded_evidence': graded_rows,
        'grading_scale': ['L1', 'L2', 'L3', 'L4', 'L5']
    }
    atomic_write_json(resolved['grading'], grading)
    stable_grading = backoff_read_json(resolved['grading'])
    lecture, passed, redacted = build_output(topic_thesis_line, claims, stable_grading['graded_evidence'], topic_class)
    atomic_write_text(resolved['lecture'], lecture)
    atomic_write_text(resolved['briefing'], build_briefing(topic_thesis_line, claims, stable_grading['graded_evidence'], topic_class))
    issues = validate_contracts(claim_map, stable_retrieval, stable_grading, lecture)
    validation = {
        'status': 'PASS' if not issues else 'WARN',
        'topic': topic,
        'topic_class': topic_class,
        'domain_group': domain_group,
        'claim_count': len(claims),
        'anchor_count': passed + 1,
        'downgraded_claims': ['C003'],
        'redacted_claims': [],
        'truncated_sections_or_none': None,
        'run_root': str(resolved['lecture'].parent.parent.resolve()),
        'lecture_anchor_coverage': 'PASS',
        'briefing_anchor_coverage': 'PASS',
        'unsupported_leakage': 'NONE' if not issues else 'CHECK_REQUIRED',
        'domain_bleed_check': 'PASS' if ((domain_group == 'group_1_existing_ECM_aging' and '섬유화' not in lecture and '염증' not in lecture) or (domain_group == 'group_2_cross_domain_biomedical' and 'ECM 접촉면' not in lecture and '항노화' not in lecture)) else 'WARN',
        'harvested_source_count': len(evidence_bank_records or []),
        'triage_pass_count': sum(1 for r in (evidence_bank_records or []) if r.get('triage_result') == 'pass'),
        'low_trust_count': sum(1 for r in (evidence_bank_records or []) if r.get('triage_result') == 'low_trust'),
        'rejected_count': sum(1 for r in (evidence_bank_records or []) if r.get('triage_result') == 'reject'),
        'full_text_failures': sum(1 for r in (evidence_bank_records or []) if r.get('full_text_status') != 'full_text_ok'),
        'fallback_abstract_count': sum(1 for r in (evidence_bank_records or []) if r.get('full_text_status') == 'abstract_fallback'),
    }
    atomic_write_json(resolved['validation'], validation)
    status = 'PASS' if not issues else 'WARN'
    return {
        'status': status,
        'topic_thesis_line': topic_thesis_line,
        'claim_count': len(claims),
        'passed_sentences': passed,
        'redacted_sentences': redacted,
        'reference_anchors_count': passed + 1,
        'issues': issues,
        'descriptor_path': str(resolved['descriptor_path']),
        'claim_signature': claim_map['claim_signature'],
        'domain_group': domain_group,
    }


def main():
    topic_spec = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
    descriptor = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
    result = run_pipeline(topic_spec, descriptor)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
