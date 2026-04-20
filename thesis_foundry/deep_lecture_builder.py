#!/usr/bin/env python3
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INTAKE = ROOT / '01_intake' / 'topic_spec_normalized.json'
SUPPORT = ROOT / '04_screening' / 'screened_support.csv'
THREAT = ROOT / '05_threat' / 'threat_matrix.csv'
OUT_DIR = ROOT / '07_drafting'
OUTLINE = OUT_DIR / 'lecture_outline_deep_v1.md'
SCRIPT = OUT_DIR / 'lecture_script_deep_v1.md'
SCRIPT_CITED = OUT_DIR / 'lecture_script_deep_v1_sentence_cited.md'


def top_pmids(path, n=5):
    rows = list(csv.DictReader(path.open('r', encoding='utf-8')))
    return [r['PMID'] for r in rows[:n] if r.get('PMID')]


def cite(pmids):
    uniq = [p for p in dict.fromkeys(pmids) if p]
    return '' if not uniq else ' [PMID: ' + ', '.join(uniq) + ']'


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    spec = json.loads(INTAKE.read_text(encoding='utf-8'))
    support_rows = list(csv.DictReader(SUPPORT.open('r', encoding='utf-8')))
    threat_rows = list(csv.DictReader(THREAT.open('r', encoding='utf-8')))
    support_pmids = [r['PMID'] for r in support_rows[:8] if r.get('PMID')]
    threat_pmids = [r['PMID'] for r in threat_rows[:6] if r.get('PMID')]
    direct_pmids = [r['PMID'] for r in support_rows if r.get('evidence_role') == 'direct_comparison_support' and r.get('PMID')][:6]
    bridge_pmids = [r['PMID'] for r in support_rows if r.get('evidence_role') == 'bridge_support' and r.get('PMID')][:6]
    proxy_pmids = [r['PMID'] for r in support_rows if r.get('evidence_role') == 'proxy_support' and r.get('PMID')][:6]
    mixed_pmids = direct_pmids[:3] + bridge_pmids[:2] + threat_pmids[:2]
    head_to_head_absent = len(direct_pmids) == 0

    outline = """# Lecture Outline Deep v1

1. Thesis Framing
2. Why Format Might Matter
3. What the Comparison Evidence Actually Shows
4. What Proxy Biology Adds
5. Limits and Structural Challenges
6. Evidence-Bounded Conclusion
"""
    OUTLINE.write_text(outline, encoding='utf-8')

    if head_to_head_absent:
        opening1 = '제가 오늘 다루려는 주장은 비교형입니다. 다만 현재 직접적인 head-to-head 비교 문헌은 충분하지 않기 때문에, 이 발표는 superiority를 확정하는 강의가 아니라 hypothesis-bounded comparison lecture로 읽는 것이 맞습니다.'
        opening2 = '즉 micronized matrix와 sheet-type matrix가 다를 수 있다는 점은 논의할 수 있지만, 더 낫다고 확정하는 표현은 현재 단계에서 잠가두어야 합니다.'
        conclusion1 = '따라서 현재 문헌은 micronized format이 sheet format과 다른 interaction profile을 가질 수 있다는 논의까지는 지지하지만, 더 유리하다고 비교 확정하는 수준까지는 아직 올라오지 못했습니다.'
        conclusion2 = 'regeneration 쪽 해석은 bridge-level support가 더 많고, anti-aging 쪽은 그보다 더 제한적으로 다루는 것이 현재 가장 방어 가능한 정리입니다.'
        format_detail = '이때 중요한 것은 particulate 또는 micronized format이 단순히 작아진 matrix라는 점이 아니라, 조직과 만나는 방식 자체를 바꿀 수 있다는 점입니다. sheet형 matrix는 구조적 면적과 층위를 유지하는 반면, micronized format은 분산성, 노출 양상, host accessibility, infiltration dynamics를 다르게 만들 가능성이 있습니다.'
        comparison_read = '따라서 현재 비교형 문헌을 읽을 때도 핵심 질문은 어떤 format이 더 좋으냐가 아니라, 어떤 format이 어떤 biologic context에서 다른 반응을 유도할 수 있느냐입니다. 이 점이 확보되지 않으면 comparison thesis는 쉽게 proxy biology essay로 무너집니다.'
    else:
        opening1 = f"제가 오늘 주장하려는 바는 분명합니다. {spec['main_thesis']}."
        opening2 = '이 주장은 direct clinical proof를 말하는 것이 아니라, 현재 literature에서 어떤 방향의 해석이 더 강하게 지지되는가를 묻는 주장입니다.'
        conclusion1 = '따라서 현재 근거를 support와 threat를 함께 놓고 보면, micronized format이 selected contexts에서 distinct or advantageous interaction profile을 가질 가능성은 방어 가능합니다.'
        conclusion2 = '다만 regeneration 주장과 anti-aging 주장은 같은 강도로 말할 수 없고, anti-aging 쪽은 더 제한적으로 다루는 것이 맞습니다.'
        format_detail = '이때 핵심은 matrix biology 일반론이 아니라 format difference입니다. micronized 또는 particulate format은 sheet형 matrix보다 surface exposure, dispersibility, degradation contact, host accessibility 측면에서 다른 tissue interface를 만들 수 있고, 바로 이 차이가 recruitment, infiltration, remodeling의 방향을 바꿀 여지를 만듭니다.'
        comparison_read = '따라서 비교형 thesis에서 먼저 물어야 할 것은 fragment가 biologically active한가가 아니라, format 차이가 실제로 host response와 tissue interaction 차이로 이어지는가입니다. direct comparison evidence가 충분하지 않더라도, 적어도 bridge evidence가 이 비교축을 계속 붙들고 있어야 합니다.'

    script = f"""# Deep Lecture Script v1

## Part 1. Thesis Framing
{opening1}
{opening2}

## Part 2. Why Format Might Matter
이 비교형 thesis에서 핵심은 fragment biology 자체가 아니라 format difference입니다. micronized, particulate, powdered format은 sheet형 matrix와 비교할 때 surface area, dispersibility, degradation exposure, host accessibility, cell interaction dynamics가 다를 가능성이 있습니다. 따라서 format이 다르면 tissue interaction profile도 달라질 수 있다는 것이 이 논의의 출발점입니다.
{format_detail}

## Part 3. What the Comparison Evidence Actually Shows
현재 문헌에서 가장 먼저 확인해야 하는 것은 실제 비교축을 다루는 근거입니다. direct comparison evidence가 충분한지, 아니면 bridge-level evidence가 중심인지, 그리고 format-dependent recruitment, infiltration, remodeling 차이가 어느 정도까지 지지되는지를 구분해야 합니다.
{comparison_read}
따라서 comparison thesis의 결론은 proxy biology가 아니라 이 비교축의 근거에서 먼저 나와야 합니다.

## Part 4. What Proxy Biology Adds
그 다음에야 proxy biology가 의미를 가집니다. matrikine 또는 ECM-derived signaling plausibility는 왜 micronized format discussion이 biologically interesting한지 설명하는 보조 모듈입니다. 다시 말해 proxy biology는 format comparison을 대체하는 근거가 아니라, format-dependent interpretation이 왜 생물학적으로 말이 되는지 보강하는 배경입니다. 하지만 이 파트는 format comparison 자체를 대신하지는 못합니다.

## Part 5. Limits and Structural Challenges
여기서는 구조적 한계를 분명히 봐야 합니다. direct head-to-head 비교 문헌이 충분한지, context dependence가 큰지, inflammation이나 fibrosis 같은 adverse response risk가 실제로 어느 정도인지, 그리고 regeneration 관련 support를 anti-aging로 같은 강도로 확장할 수 있는지 따로 봐야 합니다. comparison thesis에서는 head-to-head absence 자체가 하나의 challenge이고, 이 구조적 공백은 단순한 caution이 아니라 결론 강도를 직접 제한하는 요소입니다.

## Part 6. Evidence-Bounded Conclusion
{conclusion1}
{conclusion2}
"""
    SCRIPT.write_text(script, encoding='utf-8')

    cited = f"""# Deep Lecture Script v1

## Part 1. Thesis Framing
{opening1}{cite(direct_pmids[:3] + bridge_pmids[:2] + threat_pmids[:2])}
{opening2}{cite(threat_pmids[:3] + bridge_pmids[:2])}

## Part 2. Why Format Might Matter
이 비교형 thesis에서 핵심은 fragment biology 자체가 아니라 format difference입니다{cite(direct_pmids[:3] + bridge_pmids[:2])}.
micronized, particulate, powdered format은 sheet형 matrix와 비교할 때 surface area, dispersibility, degradation exposure, host accessibility, cell interaction dynamics가 다를 가능성이 있습니다{cite(bridge_pmids[:4] + direct_pmids[:2])}.
따라서 format이 다르면 tissue interaction profile도 달라질 수 있다는 것이 이 논의의 출발점입니다{cite(bridge_pmids[:4])}.
{format_detail}{cite(bridge_pmids[:4] + direct_pmids[:2])}

## Part 3. What the Comparison Evidence Actually Shows
현재 문헌에서 가장 먼저 확인해야 하는 것은 실제 비교축을 다루는 근거입니다{cite(direct_pmids[:4] + bridge_pmids[:2])}.
direct comparison evidence가 충분한지, 아니면 bridge-level evidence가 중심인지, 그리고 format-dependent recruitment, infiltration, remodeling 차이가 어느 정도까지 지지되는지를 구분해야 합니다{cite(direct_pmids[:4] + bridge_pmids[:3])}.
{comparison_read}{cite(direct_pmids[:4] + bridge_pmids[:3] + threat_pmids[:2])}
따라서 comparison thesis의 결론은 proxy biology가 아니라 이 비교축의 근거에서 먼저 나와야 합니다{cite(direct_pmids[:3] + threat_pmids[:2])}.

## Part 4. What Proxy Biology Adds
그 다음에야 proxy biology가 의미를 가집니다{cite(proxy_pmids[:3])}.
matrikine 또는 ECM-derived signaling plausibility는 왜 micronized format discussion이 biologically interesting한지 설명하는 보조 모듈입니다{cite(proxy_pmids[:4])}.
다시 말해 proxy biology는 format comparison을 대체하는 근거가 아니라, format-dependent interpretation이 왜 생물학적으로 말이 되는지 보강하는 배경입니다{cite(proxy_pmids[:4] + bridge_pmids[:2])}.
하지만 이 파트는 format comparison 자체를 대신하지는 못합니다{cite(proxy_pmids[:2] + threat_pmids[:2])}.

## Part 5. Limits and Structural Challenges
여기서는 구조적 한계를 분명히 봐야 합니다{cite(threat_pmids[:3])}.
direct head-to-head 비교 문헌이 충분한지, context dependence가 큰지, inflammation이나 fibrosis 같은 adverse response risk가 실제로 어느 정도인지, 그리고 regeneration 관련 support를 anti-aging로 같은 강도로 확장할 수 있는지 따로 봐야 합니다{cite(threat_pmids[:5] + direct_pmids[:2])}.
comparison thesis에서는 head-to-head absence 자체가 하나의 challenge이고, 이 구조적 공백은 단순한 caution이 아니라 결론 강도를 직접 제한하는 요소입니다{cite(threat_pmids[:4] + direct_pmids[:2])}.

## Part 6. Evidence-Bounded Conclusion
{conclusion1}{cite(direct_pmids[:3] + bridge_pmids[:3] + threat_pmids[:3])}
{conclusion2}{cite(bridge_pmids[:3] + threat_pmids[:3])}
"""
    SCRIPT_CITED.write_text(cited, encoding='utf-8')
    print({'outline': str(OUTLINE), 'script': str(SCRIPT), 'script_cited': str(SCRIPT_CITED)})


if __name__ == '__main__':
    main()
