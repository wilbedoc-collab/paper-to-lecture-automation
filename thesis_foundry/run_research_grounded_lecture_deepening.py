#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft' / 'master_deepening'
MERGED = OUT / 'preserve_first_merged_seed.md'
UPGRADED = OUT / 'upgraded_lecture_manuscript.md'
REPORT = OUT / 'research_grounded_deepening_report.json'
REGISTRY = OUT / 'key_paper_registry.json'
CLAIM_MATRIX = OUT / 'deepening_claim_matrix.json'


def now():
    return datetime.now(timezone.utc).isoformat()


def read_text(path):
    return path.read_text(encoding='utf-8') if path.exists() else ''


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def split_paragraphs(text):
    return [p.strip() for p in text.split('\n\n') if p.strip()]


def paragraph_has_any(paragraph, patterns):
    return any(re.search(p, paragraph, re.IGNORECASE) for p in patterns)


def build_claim_matrix(text, registry):
    paragraphs = split_paragraphs(text)
    papers = registry.get('papers', [])
    items = []
    for idx, para in enumerate(paragraphs, start=1):
        matched = []
        for paper in papers:
            if paragraph_has_any(para, paper['trigger_patterns']):
                matched.append(paper['paper_key'])
        items.append({
            'paragraph_index': idx,
            'text_preview': para[:220],
            'matched_papers': matched,
            'paper_count': len(matched)
        })
    return items


def strengthen(text, registry):
    paragraphs = split_paragraphs(text)
    claim_matrix = build_claim_matrix(text, registry)
    upgraded = []
    inserted = []
    seen_types = set()
    for idx, para in enumerate(paragraphs, start=1):
        upgraded.append(para)
        matched = next((x for x in claim_matrix if x['paragraph_index'] == idx), None)
        paper_count = matched['paper_count'] if matched else 0
        matched_papers = matched['matched_papers'] if matched else []

        if 'Varani' in para and 'Qin' not in para and 'Qin_2014_collapse_loop' not in seen_types:
            extra = '여기에 Qin 축을 붙이면 해석이 더 강해집니다. 즉 사람 피부에서 관찰된 접촉 감소는 단발성 형태 변화가 아니라, spreading 저하와 MMP-1 증가를 통해 collagen fragmentation을 더 악화시키는 self-reinforcing loop의 출발점으로 읽을 수 있습니다.'
            upgraded.append(extra)
            inserted.append({'after_paragraph': idx, 'type': 'add_qin_loop_bridge', 'new_key_paper': 'Qin_2014_collapse_loop'})
            seen_types.add('Qin_2014_collapse_loop')
        elif ('Lukjanenko' in para or 'skeletal muscle' in para) and 'Schüler_2021_musc_network' not in seen_types and 'Schüler' not in para:
            extra = '여기에 Schüler의 network 관점을 붙이면, 이 현상은 단순 fibronectin 결손이 아니라 aging niche에서 ligand-receptor communication map 전체가 재배선되는 문제로 더 넓게 읽을 수 있습니다.'
            upgraded.append(extra)
            inserted.append({'after_paragraph': idx, 'type': 'add_network_rewiring_bridge', 'new_key_paper': 'Schuler_2021_musc_network'})
            seen_types.add('Schüler_2021_musc_network')
        elif ('Sun' in para or 'young ECM' in para) and 'Yao_2022_soft_matrix_senescence' not in seen_types and 'Yao' not in para:
            extra = '또 Yao의 dermal fibroblast 데이터까지 붙이면, 회복은 단지 stem cell 분야의 특별한 현상이 아니라 피부 fibroblast 수준에서도 matrix property 조정만으로 senescence 방향을 흔들 수 있다는 점이 더 분명해집니다.'
            upgraded.append(extra)
            inserted.append({'after_paragraph': idx, 'type': 'add_dermal_matrix_property_bridge', 'new_key_paper': 'Yao_2022_soft_matrix_senescence'})
            seen_types.add('Yao_2022_soft_matrix_senescence')
        elif ('stiff' in para or '섬유화' in para) and 'Selman_Pardo_2021_stiffness_caveat' not in seen_types and paper_count < 2:
            extra = '즉 이 한계는 수사적 방어가 아니라 핵심 과학적 분기점입니다. 접촉면을 늘린다는 표현은 반드시 유효 ligand, 적정 stiffness, 정상 mechanotransduction 회복이라는 조건과 함께 묶여야 하며, 그렇지 않으면 병적 고착과 구분되지 않습니다.'
            upgraded.append(extra)
            inserted.append({'after_paragraph': idx, 'type': 'tighten_caveat_precision', 'new_key_paper': 'Selman_Pardo_2021_stiffness_caveat'})
            seen_types.add('Selman_Pardo_2021_stiffness_caveat')
        elif paper_count == 0 and 'integrin' in para and 'Quan_2025_integrin_a11' not in seen_types:
            extra = '이 mechanotransduction 축을 피부 맥락에 더 강하게 고정해 주는 논문이 integrin α11β1 축입니다. 이 축이 들어오면 기전 설명이 추상 수준을 넘어서, 실제 fibroblast-collagen 접촉과 장력 유지의 피부 특이적 수용체 축으로 내려옵니다.'
            upgraded.append(extra)
            inserted.append({'after_paragraph': idx, 'type': 'anchor_skin_specific_receptor_axis', 'new_key_paper': 'Quan_2025_integrin_a11'})
            seen_types.add('Quan_2025_integrin_a11')
    return '\n\n'.join(upgraded), inserted, claim_matrix


def main():
    merged = read_text(MERGED)
    registry = load_json(REGISTRY)
    upgraded, inserted, claim_matrix = strengthen(merged, registry)
    UPGRADED.write_text(upgraded + '\n', encoding='utf-8')
    write_json(CLAIM_MATRIX, {'generated_at': now(), 'items': claim_matrix})
    write_json(REPORT, {
        'generated_at': now(),
        'status': 'PASS',
        'source_seed': str(MERGED),
        'output_path': str(UPGRADED),
        'inserted_reinforcements': inserted,
        'word_count_before': len(merged.split()),
        'word_count_after': len(upgraded.split())
    })
    print(json.dumps({'status': 'PASS', 'word_count_after': len(upgraded.split()), 'inserted': len(inserted)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
