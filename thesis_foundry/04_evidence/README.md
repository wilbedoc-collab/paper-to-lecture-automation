# 04_evidence

이 디렉토리는 retrieval 이후 full-text parsing artifact를 소비해 evidence card를 생성하는 PLA evidence layer입니다.

## 역할
- ParsingPDF subsystem 산출물 소비
- evidence role 분류
- evidence card 생성
- thesis packet / lecture packet의 입력 재료 제공

## 핵심 입력
- `../03_harvest/parsing_handoff_manifest.json`
- parser output manifest
- artifact markdown path
- registry bundle path

## 핵심 출력
- `evidence_cards.json`
- `evidence_cards_summary.json`

## 설계 원칙
- PDF 원문을 직접 읽지 않고 parser artifact를 읽는다
- provenance를 유지한다
- 초기 분류기는 rule-based + registry-assisted 보수적 분류를 사용한다
- ParsingPDF는 외부 subsystem으로 유지한다
