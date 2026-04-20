#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOPIC = ROOT / '01_intake' / '01_주제맵.yaml'
CLUSTERS = ROOT / '05_clusters' / '02_테마클러스터.json'
SCORED = ROOT / '04_screening' / 'exploration_scored.json'
OUTDIR = ROOT / '07_outputs'
TREND = OUTDIR / '03_트렌드_매핑_보고서.md'
SIGNAL = OUTDIR / '04_시그널대노이즈_보고서.md'
THESIS = OUTDIR / '05_후보_thesis.md'


def main():
    topic = TOPIC.read_text(encoding='utf-8')
    clusters = json.loads(CLUSTERS.read_text(encoding='utf-8'))
    scored = json.loads(SCORED.read_text(encoding='utf-8'))
    strong = [c['cluster_name'] for c in clusters if c['confidence_score'] >= 4]
    emerging = [c['cluster_name'] for c in clusters if 2.5 <= c['confidence_score'] < 4]
    tier1 = [r for r in scored if r['tier'] == 'Tier 1']
    tier2 = [r for r in scored if r['tier'] == 'Tier 2']

    trend_md = f"""# 03_트렌드_매핑_보고서

## 1. Executive Summary
ECM과 longevity 주제는 현재 직접 longevity proof보다는 ECM biology, aging connection, 피부 미세환경 축에서 더 강한 탐색 신호가 보입니다.

## 2. Strong Signals
- {', '.join(strong) if strong else '없음'}

## 3. Emerging Signals
- {', '.join(emerging) if emerging else '없음'}

## 4. Main Themes
- ECM-노화 연결
- 피부/fibroblast/미세환경
- 기초 ECM biology

## 5. Trend Interpretation
현재 field는 longevity를 직접 입증하는 쪽보다 aging biology와 ECM remodeling의 연결을 통해 간접적으로 확장되는 흐름으로 읽힙니다.

## 6. Tensions and Gaps
- direct longevity evidence 부족
- anti-aging translation의 강도 제한
- concept는 많지만 direct human relevance는 상대적으로 약함

## 7. Hype-Prone Zones
- 현재 pubmed_only 입력이라 Tier 4 hype zone 평가는 제한적입니다.

## 8. Candidate Lecture Frames
- ECM을 노화의 배경이 아니라 미세환경 축으로 읽기
- longevity 담론에서 ECM의 위치 재정의

## 9. Recommended Next Step
- direct longevity cluster와 skin-aging cluster를 분리해 추가 탐색
"""

    signal_md = f"""# 04_시그널대노이즈_보고서

## Tier 1/2 evidence-backed signals
- Tier 1 count: {len(tier1)}
- Tier 2 count: {len(tier2)}
- ECM biology와 aging/skin microenvironment 연결은 비교적 읽을 만한 시그널이 있습니다.

## Tier 3 translational observation signals
- 이번 입력은 pubmed_only여서 별도 Tier 3 수집 없음

## Tier 4 media/market noise
- 이번 입력은 pubmed_only여서 Tier 4 수집 없음

## caveats
- longevity 자체 direct evidence는 약할 수 있습니다.
- 탐색형 결과이며 thesis 확정 전 단계입니다.

## confidence limits
- source_policy 제한 때문에 market/media hype 판정은 제한적입니다.
"""

    thesis_md = """# 05_후보_thesis

## candidate thesis generation deferred
- 현재 탐색 결과만으로는 강한 후보 thesis를 자동 확정하기보다, direct longevity signal과 skin-aging translation signal을 더 분리 수집하는 편이 안전합니다.
"""

    OUTDIR.mkdir(parents=True, exist_ok=True)
    TREND.write_text(trend_md, encoding='utf-8')
    SIGNAL.write_text(signal_md, encoding='utf-8')
    THESIS.write_text(thesis_md, encoding='utf-8')
    print(json.dumps({'trend_report': str(TREND), 'signal_report': str(SIGNAL), 'candidate_thesis': str(THESIS)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
