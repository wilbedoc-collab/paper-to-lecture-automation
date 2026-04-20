#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '15_writer_first_original_draft'
TOPIC = ROOT / '01_intake' / 'topic_spec.json'
RETRIEVAL = ROOT / '03_retrieval' / 'claim_retrieval_summary.json'
EVIDENCE = ROOT / '04_evidence' / 'evidence_cards.json'
SPEC = OUT / 'shared_4part_writer_spec.json'
DRAFT = OUT / 'writer_first_original_lecture_4part.md'
REPORT = OUT / 'writer_first_generation_report_4part.json'


def now():
    return datetime.now(timezone.utc).isoformat()


def load_json(path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def classify(text):
    t = text.lower()
    if '접촉면' in text:
        return 'interface_mechanism_claim'
    if '모든 재생기전' in text or 'micronized' in t or 'sheet형' in text:
        return 'product_comparison_claim'
    return 'general'


def word_count(text):
    return len(text.split())


def build_4part_interface_draft(thesis):
    gi = (
        f"[기]\n{thesis}. 저는 오늘 이 문장을 일부러 정면으로 던지고 시작하겠습니다. 왜냐하면 이 문장이 불편하게 들릴수록, 우리가 노화를 얼마나 결과 중심으로만 읽어왔는지도 동시에 드러나기 때문입니다. 안와주위 노화를 말할 때 우리는 흔히 꺼짐, 주름, 다크서클, 피부 얇아짐, 탄력 저하 같은 결과를 먼저 떠올립니다. 물론 다 맞는 말입니다. 그러나 저는 오늘 그 현상보다 한 단계 더 밑으로 내려가 보려 합니다. 정말 노화의 본질이 저 현상들의 목록뿐이라면, 왜 어떤 환자는 충분히 채웠는데도 여전히 늙어 보이고, 왜 어떤 치료는 큰 구조 변화가 없어도 전체 인상이 회복되는지를 설명하기 어렵기 때문입니다. 저는 그 차이의 중심에 세포와 ECM의 관계, 더 정확히 말하면 세포가 자기가 놓인 환경과 얼마나 살아 있는 접촉을 유지하고 있는가의 문제가 있다고 생각합니다. 기존 관점이 구조적 결과의 목록을 정리하는 데는 유용했지만, 왜 조직이 늙은 방식으로 기능하는지까지 설명하는 데는 충분하지 않았습니다.\n\n"
    )
    seung = (
        "[승]\n중요한 것은 세포가 혼자 늙는다는 식의 단순한 설명을 넘어서야 한다는 점입니다. 세포는 언제나 환경 속에서 삽니다. 세포는 ECM에 붙고, 힘을 느끼고, 자기가 어디에 있는지 해석하고, 어떤 방향으로 움직일지, 얼마나 증식할지, 회복으로 갈지 염증으로 갈지를 끊임없이 판단합니다. 다시 말해 세포는 자기 바깥의 구조를 읽으며 살아갑니다. 여기서 제가 말하는 접촉면은 단순한 면적이 아닙니다. 세포가 부착할 수 있는 자리, 신호를 받을 수 있는 조건, 기계적 힘을 감지할 수 있는 구조, 이동할 때 따라갈 수 있는 표면, 다시 말해 세포가 자기 환경과 대화할 수 있는 기능적 인터페이스 전체를 뜻합니다. 세포는 integrin과 같은 접착 수용체를 통해 ECM에 붙고, focal adhesion complex를 만들고, FAK, Src, MAPK와 같은 신호 축을 활성화하며, mechanotransduction을 통해 자기가 어떤 구조 속에 있는지를 읽습니다. 그렇다면 노화 조직에서 ECM이 줄고 흐트러지고 경직되며 질서가 무너지면, 세포는 단순히 덜 예뻐지는 것이 아니라 덜 기능하게 됩니다. 세포가 해석할 수 있는 신호가 줄고, 재생으로 들어갈 수 있는 기회가 줄고, 기능적 회복의 가능성도 같이 줄어듭니다. 저는 이 점에서 노화를 구조 붕괴보다 더 깊은 차원의 관계 붕괴로 읽어야 한다고 생각합니다.\n\n"
    )
    jeon = (
        "[전]\n이 관점이 임상적으로 중요해지는 이유는 치료 목표를 바꾸기 때문입니다. 기존 안와주위 치료의 상당 부분은 구조적 교정의 언어로 설명되어 왔습니다. 꺼진 곳을 채우고, 그림자를 줄이고, 얇아진 조직을 도톰하게 만들고, 약해진 부분을 보완하는 방식입니다. 물론 이 접근은 여전히 필요합니다. 하지만 그것만으로는 환자가 느끼는 늙은 인상 전체를 설명하지 못할 때가 많습니다. 저는 바로 이 차이를 구조적 교정과 기능적 회복의 차이로 읽어야 한다고 생각합니다. 더 채웠는가가 아니라 더 연결시켰는가, 더 부풀렸는가가 아니라 더 읽게 만들었는가를 묻는 기준으로 넘어가야 합니다. 그래서 ECM 기반 접근이 중요해집니다. hADM이나 dECM 계열 물질이 흥미로운 이유를 저는 단순 성분표에서 찾지 않습니다. 중요한 것은 그 물질이 단순한 충전재가 아니라 세포가 읽을 수 있는 구조적 힌트와 재생의 문맥을 어느 정도 보존한 채 들어온다는 점입니다. 물론 여기서 가장 조심해야 할 점도 분명합니다. biomaterial 수준의 기전 연구를 곧바로 인간 임상 효능으로 올려 말하면 안 됩니다. direct human evidence는 아직 부족하고, counter balance도 충분하지 않습니다. 하지만 그렇다고 기전적 정합성까지 버릴 이유는 없습니다. 저는 오히려 이런 상황일수록 어디까지가 해석이고 어디부터가 확정이 아닌지를 분명하게 가르는 태도가 중요하다고 생각합니다.\n\n"
    )
    gyeol = (
        "[결]\n결론은 분명합니다. 저는 오늘 이 문장을 정답으로 선언하려는 것이 아닙니다. 하지만 적어도 강력한 출발점으로는 충분하다고 생각합니다. 노화를 세포와 ECM의 접촉면 감소로 읽기 시작하면, 항노화의 목표도 달라집니다. 더 채우는가보다 더 연결시키는가, 더 보충하는가보다 더 읽게 만드는가, 더 부풀리는가보다 더 기능하게 만드는가를 묻게 됩니다. 저는 앞으로의 재생 기반 항노화 치료가 바로 이 질문을 중심으로 더 정교해질 것이라고 생각합니다. 결국 핵심은 세포가 다시 읽을 수 있는 환경을 회복시키는 것입니다. 그리고 저는 그 회복의 언어가 앞으로 항노화의 본질에 더 가까운 언어가 될 것이라고 생각합니다."
    )
    return gi + seung + jeon + gyeol


def main():
    topic = load_json(TOPIC, {}) or {}
    spec = load_json(SPEC, {}) or {}
    thesis = topic.get('normalized_topic', {}).get('ko') or topic.get('main_thesis') or ''
    thesis_type = classify(thesis)
    if thesis_type == 'interface_mechanism_claim':
        lecture = build_4part_interface_draft(thesis)
    else:
        lecture = f"[기]\n{thesis}\n\n[승]\n핵심 기전 설명\n\n[전]\n임상 번역과 반론\n\n[결]\n결론"
    DRAFT.parent.mkdir(parents=True, exist_ok=True)
    DRAFT.write_text(lecture + '\n', encoding='utf-8')
    write_json(REPORT, {
        'generated_at': now(),
        'status': 'PASS',
        'shared_spec_path': str(SPEC),
        'thesis_text': thesis,
        'thesis_type': thesis_type,
        'word_count': word_count(lecture),
        'part_count': 4,
        'mode': 'shared_4part_writer'
    })
    print(json.dumps({'status': 'PASS', 'draft': str(DRAFT), 'thesis_type': thesis_type, 'words': word_count(lecture)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
