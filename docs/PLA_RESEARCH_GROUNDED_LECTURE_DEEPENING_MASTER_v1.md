# PLA_RESEARCH_GROUNDED_LECTURE_DEEPENING_MASTER_v1

## Project name
**PLA_Research_Grounded_Lecture_Deepening_Master_v1**

## One-line definition
고품질 씨앗 원고를 입력으로 받아, 원문의 문장맛과 구조를 최대한 보존한 채 claim 단위 근거 확장과 논리 심화를 통해 더 강하고 더 정확한 최종 강의록으로 발전시키는 마스터 파이프라인.

## Core principle
- writer를 다시 갈아엎지 않는다.
- seed draft를 preserve-first로 잠근다.
- PLA는 sentence/claim/evidence deepening layer로만 작동한다.
- 문장 미용보다 research-grounded deepening이 우선이다.

## Inputs
1. seed lecture draft 1~2개
2. optional master briefing
3. structured evidence bundle
4. audience framing
5. title

## Best-use case for the current turn
- 입력 원문 2개를 받아
- 원문별 강점과 상호보완 가능성을 분석하고
- preserve-first 기준본을 만든 뒤
- 문장 단위 claim extraction과 evidence expansion을 수행해
- 더 좋은 upgraded lecture manuscript를 만든다.

## Master flow
### Phase 0. seed draft intake
- two-draft intake
- seed diff / overlap / complement analysis
- preserve zones / expandable zones marking

### Phase 1. sentence anchoring
- assign sentence ids
- build sentence index map
- mark citation-needed regions

### Phase 2. claim extraction
- classify each sentence/paragraph into:
  - direct observation
  - mechanism
  - translational extension
  - rhetorical synthesis
  - hypothesis

### Phase 3. evidence expansion
- attach direct / mechanism / translational / counter / limit evidence by claim
- escalate only weak claims to additional retrieval/full-text promotion
- log rejection reasons for non-selected papers

### Phase 4. preserve-first reinsertion
- keep strong original sentences
- only deepen weak or under-supported regions
- separate "strongly sayable" vs "hypothesis-only" language
- avoid review-tone flattening

### Phase 5. final support apparatus
- numbered manuscript
- citation placeholders / references
- appendix / supplement note
- final grounded validation

## Reused modules from existing projects
### Intake / retrieval / evidence
- `01_intake/*`
- `03_retrieval/*`
- `03_harvest/*`
- `04_evidence/*`

### Claim control
- `06_claim_control/claim_map.json`
- `06_claim_control/evidence_grading.json`
- `claim_control_layer.py`

### Sentence-level expansion
- `assign_sentence_ids_postprocess.py`
- `insert_citation_placeholders.py`
- `source_lineage_and_sentence_evidence_expansion.py`
- `08_sentence_deepening/*`
- `09_refinement_system/*`
- `10_source_lineage_sentence_evidence/*`

### Preserve-first composition
- `11_preserve_first_thesis_support/*`
- `12_lecture_composition_master/*`

## New required connectors
1. `build_seed_draft_intake_bundle.py`
2. `build_dual_seed_merge_plan.py`
3. `run_research_grounded_lecture_deepening.py`
4. `evaluate_upgraded_lecture_manuscript.py`

## Current two-seed experiment rule
- 원문 2개를 둘 다 입력으로 받는다.
- 어느 한쪽을 기계적으로 버리지 않는다.
- 다음 3가지를 먼저 계산한다:
  - stronger opening source
  - stronger evidence-backed logic source
  - stronger closing / punch source
- 최종 기준본은 단순 합치기가 아니라 preserve-first merged seed로 만든다.

## Success condition
- 입력 원문 2개 대비 final manuscript가 더 강하다.
- 더 직접적인 근거가 붙는다.
- 과장이 줄고 방어력은 올라간다.
- 원문 리듬과 강한 문장은 살아 있다.
- review tone으로 망가지지 않는다.

## Final thesis for this master project
좋은 원문을 새로 쓰는 것이 아니라, 좋은 원문을 claim-governed evidence deepening으로 더 깊고 더 단단하게 키우는 것이 최고의 강의록 생산 경로다.
