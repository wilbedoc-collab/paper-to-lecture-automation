#!/usr/bin/env python3
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SHARED = ROOT.parent / 'router_orchestrator' / '02_shared'
if str(SHARED) not in sys.path:
    sys.path.insert(0, str(SHARED))

from query_contract_validator import validate_ranked_bucketed_query_contract

VALIDATED_RANKED_INTAKE = ROOT / '01_intake' / 'ranked_query_payload_validated.json'
RANKED_INTAKE = ROOT / '01_intake' / 'ranked_query_payload.json'
LEGACY_INTAKE = ROOT / '01_intake' / 'topic_spec_normalized.json'
OUT_DIR = ROOT / '02_queries'
SUPPORT_OUT = OUT_DIR / 'queries_support.json'
COUNTER_OUT = OUT_DIR / 'queries_counter.json'
COMPARISON_CORE_OUT = OUT_DIR / 'queries_comparison_core.json'
COMPARISON_COUNTER_OUT = OUT_DIR / 'queries_comparison_counter.json'
PROXY_SUPPORT_OUT = OUT_DIR / 'queries_proxy_support.json'


def load_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def _dedupe_keep_order(items):
    return list(dict.fromkeys(item for item in items if item))


def _queries_from_bucket(data, bucket_name: str):
    bucket = data.get(bucket_name, []) or []
    return [item.get('query', '').strip() for item in bucket if isinstance(item, dict)]


def build_queries(data, ranked_mode: bool = False):
    if ranked_mode:
        thesis_type = data.get('thesis_type', '')
        support_queries = _dedupe_keep_order(
            _queries_from_bucket(data, 'queries_core')
            + _queries_from_bucket(data, 'queries_mechanism')
            + _queries_from_bucket(data, 'queries_trend')
            + _queries_from_bucket(data, 'queries_creative_bridge')
        )
        counter_queries = _dedupe_keep_order(_queries_from_bucket(data, 'queries_counter'))
        proxy_support = _dedupe_keep_order(_queries_from_bucket(data, 'queries_proxy'))

        comparison_core = []
        comparison_counter = []
        if thesis_type == 'comparison_thesis':
            comparison_core = _dedupe_keep_order(_queries_from_bucket(data, 'queries_core'))
            comparison_counter = _dedupe_keep_order(_queries_from_bucket(data, 'queries_counter'))

        return support_queries, counter_queries, comparison_core, comparison_counter, proxy_support

    main = data.get('main_thesis', '').strip()
    support_keywords = data.get('keywords_support', []) or []
    counter_keywords = data.get('keywords_counter', []) or []
    thesis_type = data.get('thesis_type', '')

    support_queries = []
    counter_queries = []
    comparison_core = []
    comparison_counter = []
    proxy_support = []

    if main:
        support_queries.append(main)
        counter_queries.append(main)

    for kw in support_keywords:
        support_queries.append(f"{main} {kw}".strip())
        support_queries.append(kw)

    for kw in counter_keywords:
        counter_queries.append(f"{main} {kw}".strip())
        counter_queries.append(kw)

    if thesis_type == 'comparison_thesis':
        comparison_core = [
            'particulate matrix versus sheet matrix host integration',
            'powdered ADM versus sheet ADM wound healing comparison',
            'micronized ECM versus sheet ECM cell infiltration remodeling',
            'particulate scaffold versus sheet scaffold macrophage polarization',
            'matrix format comparison degradation kinetics cell recruitment'
        ]
        comparison_counter = [
            'particulate matrix fibrosis inflammation adverse remodeling',
            'scaffold particle size inflammatory response matrix',
            'powdered matrix context dependent wound healing adverse response',
            'sheet versus particulate matrix comparison adverse response'
        ]
        proxy_support = [
            'matrikine biologic activity wound healing',
            'ECM degradation fragments signaling repair recruitment'
        ]
        support_queries = list(dict.fromkeys(support_queries + comparison_core + proxy_support))
        counter_queries = list(dict.fromkeys(counter_queries + comparison_counter))

    support_queries = list(dict.fromkeys(q for q in support_queries if q))
    counter_queries = list(dict.fromkeys(q for q in counter_queries if q))
    comparison_core = list(dict.fromkeys(comparison_core))
    comparison_counter = list(dict.fromkeys(comparison_counter))
    proxy_support = list(dict.fromkeys(proxy_support))
    return support_queries, counter_queries, comparison_core, comparison_counter, proxy_support


def main():
    ranked_mode = False
    if VALIDATED_RANKED_INTAKE.exists():
        intake_path = VALIDATED_RANKED_INTAKE
        ranked_mode = True
    elif RANKED_INTAKE.exists():
        intake_path = RANKED_INTAKE
        ranked_mode = True
    else:
        intake_path = LEGACY_INTAKE

    data = load_json(intake_path)

    if ranked_mode:
        validation = validate_ranked_bucketed_query_contract(data)
        if not validation.valid:
            print('[query_contract_validation_failed]', file=sys.stderr)
            for err in validation.errors:
                print(f'- {err}', file=sys.stderr)
            sys.exit(1)

    support, counter, comparison_core, comparison_counter, proxy_support = build_queries(data, ranked_mode=ranked_mode)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SUPPORT_OUT.write_text(json.dumps({"queries": support}, ensure_ascii=False, indent=2), encoding='utf-8')
    COUNTER_OUT.write_text(json.dumps({"queries": counter}, ensure_ascii=False, indent=2), encoding='utf-8')
    COMPARISON_CORE_OUT.write_text(json.dumps({"queries": comparison_core}, ensure_ascii=False, indent=2), encoding='utf-8')
    COMPARISON_COUNTER_OUT.write_text(json.dumps({"queries": comparison_counter}, ensure_ascii=False, indent=2), encoding='utf-8')
    PROXY_SUPPORT_OUT.write_text(json.dumps({"queries": proxy_support}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({"support": support, "counter": counter, "comparison_core": comparison_core, "comparison_counter": comparison_counter, "proxy_support": proxy_support}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
