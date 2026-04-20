# PLA Topic Archive

이 디렉토리는 향후 주제별 결과 보관을 위한 archive root입니다.

현재 상태:
- 기본 동작은 OFF
- 기존 작업 경로(01_intake / 02_queries / 03_harvest)는 그대로 유지
- tmp 기반 smoke / retrieval run 구조도 그대로 유지

## 목표 구조

```
archive/
  <topic_slug>/
    <timestamp>/
      01_intake/
      02_queries/
      03_harvest/
      04_evidence/
      05_summary/
      archive_manifest.json
```

예시:

```
archive/micronized_matrix_vs_sheet_matrix/2026-04-09_011500/
```

## topic_slug 규칙
- source: `main_thesis` 우선, 없으면 `source_topic`
- 소문자 변환
- 공백 -> `_`
- 영문/숫자/언더스코어만 유지
- 길면 60자 내외 절단

## timestamp 규칙
- `YYYY-MM-DD_HHMMSS`

## 스위치
- `ARCHIVE_OUTPUTS=false` 기본값
- OFF일 때는 아무 동작도 하지 않음

## 향후 archive 대상
필수:
1. `01_intake/topic_spec_normalized.json`
2. `01_intake/ranked_query_payload.json`
3. `01_intake/ranked_query_payload_validated.json`
4. `02_queries/queries_support.json`
5. `02_queries/queries_counter.json`
6. `02_queries/queries_comparison_core.json`
7. `02_queries/queries_comparison_counter.json`
8. `02_queries/queries_proxy_support.json`

조건부:
9. `03_harvest/` retrieval 결과
10. evidence card 결과물
11. retrieval / quality summary
12. 최종 thesis summary 또는 review packet
