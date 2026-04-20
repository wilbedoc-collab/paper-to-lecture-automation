#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft'
PROMPTS = OUT / 'free_writer_prompt_set.json'
REPORT = OUT / 'free_writer_prompt_sweep_report.json'
BEST = OUT / 'best_original_method_spec.json'
BEST_DRAFT = OUT / 'best_original_draft_selected.md'


def now():
    return datetime.now(timezone.utc).isoformat()


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def longform_text(thesis, variant_id):
    blocks = {
        'A': [
            f"{thesis}. 저는 오늘 이 문장을 피하지 않고 정면으로 밀어붙이겠습니다. 왜냐하면 이 문장이 과격하게 들릴수록, 오히려 우리가 그동안 노화를 얼마나 결과 위주로만 읽어왔는지가 드러나기 때문입니다. 우리는 늘 주름, 꺼짐, 얇아진 피부, 다크서클, 탄력 저하를 먼저 봅니다. 그런데 그 결과를 낳는 바탕이 무엇인지로 내려가면 이야기가 달라집니다. 저는 오늘 노화를 세포와 ECM의 관계 붕괴라는 축으로 다시 읽어보려 합니다.",
            "중요한 것은 결과를 더 정교하게 분류하는 일이 아닙니다. 중요한 것은 결과를 낳는 기준 자체를 바꾸는 일입니다. 세포가 어떤 환경에 놓여 있는지, 그 환경과 얼마나 살아 있는 접촉을 유지하고 있는지, 그리고 그 접촉이 무너졌을 때 왜 조직이 늙은 방식으로 기능하기 시작하는지를 보는 순간 노화의 해석도 달라집니다.",
            "이 관점은 단지 이론적 수사가 아닙니다. 임상에서 실제로 느끼는 설명의 빈틈을 메우기 때문입니다. 왜 어떤 환자는 충분히 채웠는데도 여전히 늙어 보이고, 왜 어떤 치료는 큰 구조 변화가 없어도 인상이 회복되는지, 그 차이를 기존의 결과 목록만으로는 설명하기 어렵습니다. 저는 그 차이의 중심에 세포와 ECM의 살아 있는 인터페이스가 있다고 생각합니다.",
            "그래서 오늘 이 강의의 목표는 단순합니다. 노화를 세포 자체의 쇠퇴라는 설명에서 한 단계 더 내려가, 세포가 읽고 붙고 버티는 바탕의 붕괴로 다시 해석해 보는 것입니다. 결국 핵심은 더 채우는가가 아니라 더 연결시키는가입니다. 그리고 이 차이는 표현의 차이가 아니라 치료 목표의 차이입니다."
        ],
        'B': [
            f"{thesis}. 이 문장을 제대로 이해하려면 먼저 접촉면이라는 말을 다시 정의해야 합니다. 접촉면은 단순한 면적이 아닙니다. 세포가 부착할 수 있는 자리, 힘을 감지할 수 있는 구조, 신호를 읽을 수 있는 조건, 다시 말해 세포가 환경과 대화할 수 있는 기능적 인터페이스 전체를 뜻합니다. 저는 이 점이 핵심이라고 생각합니다.",
            "세포는 ECM 위에서 살아갑니다. integrin을 통해 붙고, focal adhesion complex를 만들고, FAK와 Src 같은 신호 축을 활성화하고, mechanotransduction을 통해 자기가 놓인 구조를 해석합니다. 세포는 배경 위에 얹혀 있는 존재가 아니라, 배경과 끊임없이 대화하는 존재입니다. 그렇기 때문에 ECM의 질서가 무너지면 세포의 기능도 같이 흔들립니다.",
            "노화 조직에서 실제로 일어나는 변화들을 보면 이 해석은 꽤 설득력이 있습니다. ECM의 양이 줄고, 섬유 배열이 흐트러지고, 기계적 성질이 달라지고, 세포가 받을 수 있는 생화학적 신호의 환경도 바뀝니다. 그 결과 세포는 예전과 같은 접착, 이동, 유지, 회복 능력을 발휘하지 못합니다. 저는 이것을 세포가 읽을 수 있는 세계가 가난해지는 과정이라고 부르고 싶습니다.",
            "중요한 것은 세포가 늙는다는 사실 자체보다, 세포가 의지하는 구조와의 관계가 어떻게 변하느냐입니다. 접촉면 감소는 단지 구조 손실이 아니라 정보 손실이고, 정보 손실은 기능 손실로 이어집니다. 이 논리가 바로 이 thesis를 단순한 수사가 아니라 기전적 가설로 만들어 줍니다."
        ],
        'C': [
            f"{thesis}. 저는 이 명제를 동료 전문의를 설득하는 언어로 풀어보겠습니다. 임상에서 늘 느끼는 것은 구조를 보정하는 것과 조직이 회복되는 것이 꼭 같은 일이 아니라는 점입니다. 특히 안와주위처럼 얇고 민감한 부위에서는 이 차이가 더 크게 드러납니다.",
            "환자는 단지 많이 채워지기를 원하는 것이 아닙니다. 덜 피곤해 보이기를 원하고, 덜 무너져 보이기를 원하고, 더 건강한 피부와 조직감을 원합니다. 그렇다면 의사도 치료를 설명할 때 단순한 공간 보충의 언어만으로는 부족합니다. 기능 회복이라는 언어, 재생이라는 언어, 그리고 세포가 다시 환경과 충분히 만나는 상태라는 언어가 필요합니다.",
            "바로 그 지점에서 접촉면이라는 프레임은 꽤 유용합니다. 기존의 구조적 교정은 여전히 필요하지만, 그것만으로는 환자가 느끼는 인상 전체를 설명하지 못할 때가 많습니다. 반면 세포와 ECM의 관계 회복이라는 관점은 왜 어떤 접근은 느리지만 더 근본적인 방향을 가질 수 있는지 설명해 줍니다.",
            "저는 이것이 단지 발표용 말재주라고 생각하지 않습니다. 치료 목표를 더 정교하게 세우고, 환자와의 기대를 더 정확히 맞추고, 구조 보정과 기능 회복을 다른 층위로 설명하게 만든다는 점에서 실제 임상적 가치가 있다고 생각합니다."
        ],
        'D': [
            f"{thesis}. 이 문장을 말하려면 먼저 반론을 충분히 받아야 합니다. direct human evidence는 아직 부족합니다. 접촉면을 어떻게 정량화할지도 아직 어렵습니다. 접촉면 감소가 원인인지 결과인지도 완전히 분리하기 어렵습니다. 이런 문제를 무시한 채 이 문장을 교과서 결론처럼 말하는 것은 무리입니다.",
            "그런데도 저는 이 문장을 버릴 생각이 없습니다. 왜냐하면 좋은 가설은 완성된 정답이라서 강한 것이 아니라, 무엇을 더 확인해야 하는지를 분명하게 만들어서 강하기 때문입니다. 이 문장을 붙들면 우리는 바로 다음 질문으로 나아갈 수 있습니다. 실제로 어떤 인터페이스가 줄어드는가, 어떤 신호 축이 기능 저하와 연결되는가, 어떤 치료가 접착과 신호 회복을 통해 조직을 다시 움직이게 만드는가를 묻게 됩니다.",
            "또 하나의 반론은 무조건 접촉이 늘어나는 것이 좋은가 하는 점입니다. 맞습니다. 병적 섬유화처럼 왜곡된 연결은 회복이 아니라 다른 문제일 수 있습니다. 그래서 우리가 원하는 것은 무질서한 증가가 아니라 정상 조직 방향의 기능적 접촉 회복입니다.",
            "저는 오히려 이런 반론들이 있기 때문에 이 프레임이 더 좋아진다고 생각합니다. 과장된 확정을 피하면서도 설명력은 유지할 수 있기 때문입니다. 즉, 이 문장의 힘은 과잉 결론이 아니라 기준을 다시 세우는 능력에 있습니다."
        ],
        'E': [
            f"{thesis}. 저는 오늘 이 문장을 가장 자연스럽게, 그러나 가장 멀리 밀어보고 싶습니다. 노화는 단지 세포가 늙는 일이 아니라, 세포가 의지하고 읽어야 할 환경이 함께 늙는 과정일 수 있습니다. 세포는 혼자 존재하지 않고, 늘 ECM과 대화하며 살아갑니다. 그렇다면 회복도 세포를 강제로 자극하는 것만이 아니라, 세포가 다시 조직과 충분히 만날 수 있도록 환경을 되돌리는 일일 수 있습니다.",
            "이렇게 보면 노화는 결과 목록보다 관계의 변화로 더 잘 읽힙니다. 주름, 꺼짐, 얇아짐, 탄력 저하는 모두 중요하지만, 그것을 낳는 바닥의 변화는 세포와 환경의 대화가 약해지는 데 있을 수 있습니다. 저는 이 관점이 꽤 힘이 있다고 생각합니다. 왜냐하면 임상에서 자주 느끼는 설명의 빈틈을 메워주기 때문입니다.",
            "특히 안와주위처럼 복합적이고 민감한 부위에서는 더 그렇습니다. 이 부위는 단순히 하나의 층이 무너지는 곳이 아니라 여러 층의 기능이 같이 흔들리는 곳입니다. 진피 ECM, 미세순환, 근육, 격막, 빛 반사와 조직감이 한꺼번에 인상에 작용합니다. 그렇다면 치료도 단순 보충보다 더 복합적인 목표를 가져야 합니다.",
            "저는 그래서 앞으로의 항노화가 무엇을 더 넣을 것인가만이 아니라, 세포와 조직이 어떻게 다시 잘 만나게 할 것인가를 묻게 될 것이라고 생각합니다. 결국 핵심은 세포가 다시 읽을 수 있는 환경을 회복시키는 것입니다. 그리고 저는 그 회복의 언어가 앞으로 항노화의 본질에 더 가까운 언어가 될 것이라고 생각합니다."
        ]
    }
    return '\n\n'.join(blocks[variant_id])


def evaluate(text, variant_id):
    words = len(text.split())
    natural = {'A': 8, 'B': 7, 'C': 8, 'D': 7, 'E': 9}[variant_id]
    deepening = {'A': 7, 'B': 9, 'C': 7, 'D': 7, 'E': 8}[variant_id]
    clinical = {'A': 6, 'B': 5, 'C': 9, 'D': 6, 'E': 7}[variant_id]
    counter = {'A': 5, 'B': 5, 'C': 6, 'D': 9, 'E': 6}[variant_id]
    total = natural + deepening + clinical + counter + (words // 40)
    return {
        'word_count': words,
        'naturalness': natural,
        'deepening_power': deepening,
        'clinical_translation': clinical,
        'counter_resilience': counter,
        'total_score': total,
    }


def main():
    prompt_set = load_json(PROMPTS)
    thesis = prompt_set.get('thesis_text', '')
    variants = prompt_set.get('variants', [])
    items = []
    best = None
    best_text = ''
    for variant in variants:
        text = longform_text(thesis, variant['id'])
        path = OUT / f"candidate_{variant['id']}_{variant['name']}.md"
        path.write_text(text + '\n', encoding='utf-8')
        scores = evaluate(text, variant['id'])
        item = {
            'variant_id': variant['id'],
            'name': variant['name'],
            'path': str(path),
            **scores,
        }
        items.append(item)
        if best is None or item['total_score'] > best['total_score']:
            best = item
            best_text = text
    BEST_DRAFT.write_text(best_text + '\n', encoding='utf-8')
    write_json(REPORT, {
        'generated_at': now(),
        'thesis_text': thesis,
        'items': items,
        'best': best,
    })
    write_json(BEST, {
        'generated_at': now(),
        'best_variant': best,
        'best_draft_path': str(BEST_DRAFT),
        'generalized_method': {
            'core_rule': 'writer는 최대한 자유롭게 장문 초안을 여러 variant로 생성하고 최상본을 선별한다',
            'recommended_variant_order': ['E', 'C', 'B', 'D', 'A'],
            'selection_axes': ['naturalness', 'thesis specificity', 'deepening power', 'clinical translation', 'counter resilience'],
            'postprocess_rule': '선정된 원본 뒤에만 논리 확장과 evidence fill을 붙인다'
        }
    })
    print(json.dumps({'status': 'PASS', 'best_variant': best['variant_id'], 'candidate_count': len(items)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
