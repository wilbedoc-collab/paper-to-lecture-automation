#!/usr/bin/env python3
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

try:
    from .topic_classifier import classify_topic
    from .topic_goose_preprocessor import preprocess_topic_note
except ImportError:
    from topic_classifier import classify_topic
    from topic_goose_preprocessor import preprocess_topic_note

SCHEMA_PATH = Path(__file__).resolve().parent / 'topic_spec_schema.json'
ALLOWED_INTENTS = {'supportive', 'neutral_validation', 'counter'}
ALLOWED_BUCKETS = {'core', 'mechanism', 'proxy'}
ALLOWED_ESCALATION = {'in_vivo_validation', 'human_clinical_trial', 'direct_causal_mechanism'}
ALLOWED_RETRIEVAL_TARGETS = {'testable_thesis', 'conservative_thesis'}


def stable_topic_id(text: str):
    digest = hashlib.sha1(text.strip().encode('utf-8')).hexdigest()[:10]
    base = ''.join(ch if ch.isalnum() else '-' for ch in text.lower())
    base = '-'.join(filter(None, base.split('-')))
    return f"{base[:40]}-{digest}".strip('-')


def weaken_claim(text: str):
    replacements = {
        '결정된다': '핵심적으로 영향을 미치는지 검증한다',
        '유일한 원인': '중심 기여 요인일 수 있다',
        '반드시': '강하게 시사한다',
        '완전히 입증': '상당 부분 시사한다',
        '핵심은': '중요한 축일 수 있다',
    }
    out = text
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out


def to_yaml(obj, indent=0):
    lines = []
    sp = '  ' * indent
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, (dict, list)):
                lines.append(f"{sp}{k}:")
                lines.extend(to_yaml(v, indent + 1))
            else:
                val = json.dumps(v, ensure_ascii=False)
                lines.append(f"{sp}{k}: {val}")
    elif isinstance(obj, list):
        for item in obj:
            if isinstance(item, (dict, list)):
                lines.append(f"{sp}-")
                lines.extend(to_yaml(item, indent + 1))
            else:
                lines.append(f"{sp}- {json.dumps(item, ensure_ascii=False)}")
    return lines


def make_query(query: str, intent: str, target_bucket: str):
    return {
        'query': query,
        'intent': intent,
        'target_bucket': target_bucket,
    }


def validate_query_objects(objs):
    missing = []
    for idx, obj in enumerate(objs or []):
        for key in ['query', 'intent', 'target_bucket']:
            if key not in obj:
                missing.append(f'query_object[{idx}].{key}')
        if obj.get('intent') not in ALLOWED_INTENTS:
            missing.append(f'query_object[{idx}].intent')
        if obj.get('target_bucket') not in ALLOWED_BUCKETS:
            missing.append(f'query_object[{idx}].target_bucket')
    return missing


def validate_spec(spec: dict):
    mode = spec.get('input_mode')
    missing = []
    common_required = [
        'topic_id','source_input','safety_status','input_mode','legacy_input_mode','project_track',
        'normalized_topic','route_hint','legacy_route_hint','confidence','warnings',
        'preprocessing_used','preprocessing_source','preprocessing_artifact_path','generated_at'
    ]
    for key in common_required:
        if key not in spec:
            missing.append(key)
    if 'normalized_topic' in spec:
        for key in ['ko','en']:
            if key not in spec['normalized_topic']:
                missing.append(f'normalized_topic.{key}')
    mode_required = {
        'exploratory': ['exploration_question','theme_axes','open_questions','seed_queries'],
        'evaluative_thesis': ['thesis_candidate','testable_thesis','key_questions','seed_queries','evidence_needs','major_uncertainties','evidence_policy','primary_retrieval_target'],
        'advocacy_thesis': ['source_claim','core_thesis','stance_policy','claim_decomposition','counterargument_map','retrieval_plan','evidence_policy']
    }
    for key in mode_required.get(mode, []):
        if key not in spec:
            missing.append(key)

    query_lists = []
    if mode == 'exploratory':
        query_lists.append(spec.get('seed_queries', []))
    elif mode == 'evaluative_thesis':
        query_lists.append(spec.get('seed_queries', []))
    elif mode == 'advocacy_thesis':
        rp = spec.get('retrieval_plan', {})
        query_lists.extend([
            rp.get('supportive_queries', []),
            rp.get('neutral_validation_queries', []),
            rp.get('counter_queries', []),
        ])
    for ql in query_lists:
        missing.extend(validate_query_objects(ql))

    if 'evidence_policy' in spec:
        ceiling = spec['evidence_policy'].get('initial_claim_strength_ceiling')
        if ceiling not in {'L3', 'L4', 'L5'}:
            missing.append('evidence_policy.initial_claim_strength_ceiling')
        escalation = spec['evidence_policy'].get('required_evidence_to_escalate', [])
        if not escalation or any(v not in ALLOWED_ESCALATION for v in escalation):
            missing.append('evidence_policy.required_evidence_to_escalate')
    if mode == 'advocacy_thesis':
        target = spec.get('core_thesis', {}).get('primary_retrieval_target')
        if target not in ALLOWED_RETRIEVAL_TARGETS:
            missing.append('core_thesis.primary_retrieval_target')
    elif mode == 'evaluative_thesis':
        target = spec.get('primary_retrieval_target')
        if target not in ALLOWED_RETRIEVAL_TARGETS:
            missing.append('primary_retrieval_target')

    incomplete = bool(missing)
    status = 'WARN' if incomplete else 'PASS'
    return {
        'validation_status': status,
        'incomplete': incomplete,
        'missing_fields': missing,
        'schema_path': str(SCHEMA_PATH)
    }


def _common(source_input: str, effective_input: str, classified: dict, preprocess_meta: dict):
    mode = classified['input_mode']
    legacy_input_mode = 'exploratory_topic' if mode == 'exploratory' else 'thesis_like_topic'
    legacy_route_hint = 'exploration_mapper' if mode == 'exploratory' else 'thesis_foundry'
    warnings = list(classified.get('warnings', [])) + list(preprocess_meta.get('warnings', []))
    return {
        'topic_id': stable_topic_id(source_input),
        'source_input': source_input,
        'safety_status': classified['safety_status'],
        'input_mode': mode,
        'legacy_input_mode': legacy_input_mode,
        'project_track': 'PLA_topic_intake_v1_3_final',
        'normalized_topic': {
            'ko': effective_input,
            'en': weaken_claim(effective_input)
        },
        'route_hint': classified['route_hint'],
        'legacy_route_hint': legacy_route_hint,
        'confidence': float(classified['confidence']),
        'warnings': warnings,
        'preprocessing_used': bool(preprocess_meta['preprocessing_used']),
        'preprocessing_source': preprocess_meta['preprocessing_source'],
        'preprocessing_artifact_path': preprocess_meta['preprocessing_artifact_path'],
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'validation_status': 'PASS',
        'incomplete': False,
        'domain_framework': {
            'claim_domain': 'theoretical',
            'max_supported_domain': 'theoretical',
            'current_evidence_level': 'abstract_only'
        }
    }


def _placeholder_fill(spec: dict, validation: dict):
    retries = 0
    while validation['incomplete'] and retries < 2:
        for field in validation['missing_fields']:
            if field in spec:
                continue
            spec[field] = '추가 보강 필요(시스템 자동 기입)'
        retries += 1
        validation = validate_spec(spec)
    spec.update(validation)
    return spec


def build_topic_spec(input_text: str, force_preprocessing: bool = False):
    preprocess_meta = preprocess_topic_note(input_text)
    if force_preprocessing and not preprocess_meta['preprocessing_used']:
        preprocess_meta['preprocessing_used'] = True
        preprocess_meta['preprocessing_source'] = 'goose_note_condensation_forced'
        preprocess_meta['preprocessing_text'] = (input_text or '').strip()[:240]
    effective_input = preprocess_meta['preprocessing_text'] if preprocess_meta['preprocessing_used'] else (input_text or '').strip()
    classified = classify_topic(effective_input)

    preprocess_artifact = {
        'source_input': input_text,
        'preprocessing_used': preprocess_meta['preprocessing_used'],
        'preprocessing_source': preprocess_meta['preprocessing_source'],
        'preprocessed_text': effective_input,
        'warnings': preprocess_meta.get('warnings', [])
    }

    if classified['safety_status'] != 'safe':
        blocked = {
            'topic_id': stable_topic_id(input_text or 'blocked'),
            'source_input': input_text,
            'safety_status': classified['safety_status'],
            'input_mode': classified['input_mode'],
            'legacy_input_mode': 'exploratory_topic',
            'project_track': 'PLA_topic_intake_v1_3_final',
            'normalized_topic': {'ko': effective_input, 'en': effective_input},
            'route_hint': classified['route_hint'],
            'legacy_route_hint': 'exploration_mapper',
            'confidence': classified['confidence'],
            'warnings': classified.get('warnings', []),
            'preprocessing_used': preprocess_meta['preprocessing_used'],
            'preprocessing_source': preprocess_meta['preprocessing_source'],
            'preprocessing_artifact_path': '',
            'generated_at': datetime.now(timezone.utc).isoformat(),
            'blocked_reason': classified.get('blocked_reason', ''),
            'safety_notes': classified.get('safety_notes', [])
        }
        blocked.update(validate_spec(blocked))
        return preprocess_artifact, classified, blocked

    spec = _common(input_text, effective_input, classified, preprocess_meta)
    mode = classified['input_mode']

    if mode == 'exploratory':
        spec.update({
            'exploration_question': effective_input,
            'theme_axes': ['mechanism', 'pathogenesis', 'translation'],
            'open_questions': [
                '핵심 기전 축은 무엇인가?',
                '원인과 결과를 어떻게 구분할 수 있는가?',
                '어떤 연구 축으로 강의 구성이 가능한가?'
            ],
            'seed_queries': [
                make_query(effective_input, 'supportive', 'core'),
                make_query('ECM aging mechanism review', 'neutral_validation', 'mechanism'),
                make_query('cell aging matrix interaction review', 'neutral_validation', 'proxy')
            ],
            'evidence_needs': ['overview review', 'mechanistic framing']
        })
    elif mode == 'evaluative_thesis':
        testable = weaken_claim(effective_input)
        spec.update({
            'thesis_candidate': effective_input,
            'testable_thesis': testable,
            'primary_retrieval_target': 'testable_thesis',
            'key_questions': [
                '관련성이 재현성 있게 관찰되는가?',
                '기전 연결고리가 충분한가?',
                '원인과 결과를 구분할 수 있는가?'
            ],
            'seed_queries': [
                make_query(testable, 'supportive', 'core'),
                make_query('aging ECM adhesion review', 'neutral_validation', 'mechanism'),
                make_query('ECM change cause or consequence aging', 'counter', 'proxy')
            ],
            'evidence_needs': [
                'mechanistic evidence',
                'causality-vs-correlation evidence',
                'domain-appropriate supporting studies'
            ],
            'major_uncertainties': [
                'domain overshoot risk',
                'causality vs correlation confusion',
                'clinical extension uncertainty'
            ],
            'evidence_policy': {
                'contradiction_logging': 'required',
                'escalation_rules': ['more direct evidence required before stronger claim'],
                'downgrade_rules': ['correlation-only evidence stays hypothesis-level'],
                'initial_claim_strength_ceiling': 'L4',
                'required_evidence_to_escalate': ['direct_causal_mechanism', 'in_vivo_validation']
            },
            'claim_domain': 'theoretical',
            'max_supported_domain': 'in_vitro',
            'current_evidence_level': 'abstract_only'
        })
    else:
        raw = effective_input
        advocacy = raw.replace('결정된다', '핵심 규정 요인으로 볼 수 있다').replace('핵심은', '핵심 축은')
        testable = weaken_claim(raw)
        conservative = weaken_claim(testable).replace('핵심적으로 영향을 미치는지 검증한다', '중요한 기여 요인일 수 있다')
        spec.update({
            'source_claim': {
                'original_text': raw,
                'user_intended_direction': '사용자 주장 방향 보존'
            },
            'core_thesis': {
                'raw_thesis': raw,
                'advocacy_thesis': advocacy,
                'testable_thesis': testable,
                'conservative_thesis': conservative,
                'primary_retrieval_target': 'testable_thesis'
            },
            'stance_policy': {
                'stance': 'direction_preserving_but_tested',
                'style': 'evidence_constrained',
                'drafting_goal': '보수형 검증 가능 재서술'
            },
            'claim_decomposition': {
                'primary_claim': advocacy,
                'supporting_subclaims': [
                    {'text': 'ECM 접촉 변화는 세포 기능 변화와 연결될 수 있다', 'claim_domain': 'in_vitro'},
                    {'text': '부착 신호 변화는 노화 관련 경로에 영향을 줄 수 있다', 'claim_domain': 'theoretical'},
                    {'text': '접촉면 확대 전략은 개입 가설이 될 수 있다', 'claim_domain': 'in_vivo'}
                ],
                'required_mechanistic_links': ['adhesion signaling', 'mechanotransduction', 'senescence pathway coupling']
            },
            'counterargument_map': {
                'must_address': [
                    '상관관계를 인과로 과대해석했을 수 있음',
                    'in vitro 결과를 임상으로 과잉 일반화할 수 있음',
                    'ECM 변화가 결과일 가능성을 배제하지 못함'
                ],
                'likely_reviewer_pushback': [
                    '대체 설명 변수 부족',
                    '직접 개입 근거 부족',
                    '임상 도메인 점프 위험'
                ],
                'reversal_risks': ['causality reversal', 'domain overshoot', 'single-factor reductionism']
            },
            'retrieval_plan': {
                'supportive_queries': [
                    make_query(testable, 'supportive', 'core'),
                    make_query('ECM adhesion senescence mechanism', 'supportive', 'mechanism'),
                    make_query('cell matrix contact surface area aging', 'supportive', 'mechanism')
                ],
                'neutral_validation_queries': [
                    make_query('ECM aging association review', 'neutral_validation', 'core'),
                    make_query('cell matrix contact aging evidence', 'neutral_validation', 'proxy')
                ],
                'counter_queries': [
                    make_query('ECM adhesion aging contradiction', 'counter', 'mechanism'),
                    make_query('alternative causes of cellular senescence', 'counter', 'proxy')
                ]
            },
            'evidence_policy': {
                'contradiction_logging': 'required',
                'escalation_rules': ['clinical claim requires clinical evidence', 'mechanistic-only evidence caps thesis'],
                'downgrade_rules': ['in_vitro -> not clinical', 'absolute wording -> probabilistic wording'],
                'initial_claim_strength_ceiling': 'L4',
                'required_evidence_to_escalate': ['direct_causal_mechanism', 'in_vivo_validation']
            },
            'claim_domain': 'theoretical',
            'max_supported_domain': 'in_vitro',
            'current_evidence_level': 'abstract_only'
        })

    validation = validate_spec(spec)
    spec = _placeholder_fill(spec, validation)
    return preprocess_artifact, classified, spec


def write_topic_artifacts(base_dir: Path, input_text: str, force_preprocessing: bool = False):
    base_dir.mkdir(parents=True, exist_ok=True)
    preprocess_artifact, classified, spec = build_topic_spec(input_text, force_preprocessing=force_preprocessing)

    preprocess_path = base_dir / 'topic_preprocess.json'
    preprocess_path.write_text(json.dumps(preprocess_artifact, ensure_ascii=False, indent=2), encoding='utf-8')
    spec['preprocessing_artifact_path'] = str(preprocess_path)

    (base_dir / 'topic_classification.json').write_text(json.dumps(classified, ensure_ascii=False, indent=2), encoding='utf-8')
    (base_dir / 'topic_spec.json').write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding='utf-8')
    (base_dir / 'topic_spec.yaml').write_text('\n'.join(to_yaml(spec)) + '\n', encoding='utf-8')
    validation = {k: spec[k] for k in ['validation_status', 'incomplete', 'missing_fields'] if k in spec}
    validation['topic_id'] = spec['topic_id']
    validation['input_mode'] = spec['input_mode']
    validation['safety_status'] = spec['safety_status']
    (base_dir / 'topic_spec_validation.json').write_text(json.dumps(validation, ensure_ascii=False, indent=2), encoding='utf-8')
    return preprocess_artifact, classified, spec, validation
