# PLA Canonical Structure (2026-04-18)

## Canonical active path
1. `01_intake/`
   - `topic_preprocess.json`
   - `topic_classification.json`
   - `topic_spec.yaml`
   - `topic_spec.json`
   - `topic_spec_validation.json`
   - `domain_lexicon_registry.json`
   - `synonym_expansion_manifest.json`
   - `query_candidate_draft.json`
   - `ranked_query_payload_validated.json`

2. `03_retrieval/`
   - `retrieval_preview_report.json`
   - `query_refinement_log.jsonl`
   - `finalization_validation_report.json`
   - `title_abstract_screening.jsonl`
   - `rejection_log.jsonl`
   - `fulltext_promotion_manifest.json`
   - `claim_retrieval_summary.json`
   - `screening_promotion_quality_report.json`
   - `screening_promotion_quality_log.jsonl`
   - `screening_promotion_repair_suggestions.json`

3. `03_harvest/`
   - `parsing_handoff_manifest.json`
   - `parsing_handoff_validation_report.json`
   - `parsing_handoff_validation_log.jsonl`
   - `parsing_handoff_repair_suggestions.json`

4. `04_evidence/`
   - `evidence_cards.json`
   - `evidence_cards_trace_validation_report.json`
   - `evidence_cards_semantic_quality_report.json`
   - `evidence_cards_semantic_quality_log.jsonl`

## Canonical active scripts
- `retrieval_bridge_v4.py`
- `validate_screening_promotion_quality.py`
- `build_parsing_handoff_manifest.py`
- `validate_parsing_handoff.py`
- `build_evidence_cards.py`
- `validate_evidence_cards_trace.py`
- `validate_evidence_cards_semantic_quality.py`
- `claim_control_layer.py`

## Archived on 2026-04-18
- `_archive_2026-04-18/validation_runs/`
  - prior boundary / patch / integration validation runs
- `_archive_2026-04-18/tmp_runs/`
  - old tmp experiment artifacts
- `_archive_2026-04-18/obsolete_outputs/`
  - outdated intake/evidence sample outputs

## Cleanup rule
- New experimental validations should go under `_archive_...` after closure unless promoted into canonical path.
- `tmp/` should not be reintroduced as a long-term storage rail for settled PLA outputs.
