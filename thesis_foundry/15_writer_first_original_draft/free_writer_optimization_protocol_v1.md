# Free Writer Optimization Protocol v1

## Goal
입력문 1개가 들어왔을 때, 원본 writer 자유도를 최대한 유지한 상태에서 가장 강한 발표문 원본을 찾는다.

## Principles
1. writer에는 최소 제약만 준다.
2. 구조화와 논문 채우기는 원본 뒤로 미룬다.
3. 같은 입력으로 여러 prompt variant를 돌린다.
4. 가장 강한 원본을 고르고, 그 이유를 기록한다.
5. 특정 주제에만 맞는 요령이 아니라 범용 규칙으로 남긴다.

## Shared minimal constraints
- 발표문으로 쓸 것
- 리투오빠 페르소나를 유지할 것
- 최대한 자연스럽고 길게 심화할 것
- 과장된 확정은 피하되 압력은 유지할 것
- 참고 자료 내용을 복사하지 말 것

## Prompt variants
- A: 선언형 thesis pressure
- B: 기전 심화형
- C: 임상 설득형
- D: 반론-회수형
- E: 자유 장문형

## Evaluation axes
- opening pressure
- 논리 전개 지속력
- 심화 능력
- 발표문 자연성
- 리투오빠 문체 유사성
- thesis specificity
- 후속 확장 잠재력

## Deliverables
- prompt set json
- candidate drafts
- comparison report
- best draft selection
- generalized method spec
