# Module Mapping

## Primary target modules
1. thesis_normalizer
2. thesis_query_builder
3. evidence_harvester
4. evidence_polarity_screener
5. threat_assessor
6. thesis_weighted_table_builder
7. sentence_citation_mapper
8. deep_lecture_builder
9. final_boundary_guard

## Initial reuse mapping
- thesis_normalizer -> CREATE_NEW_MODULE
- thesis_query_builder -> PARAMETERIZE existing query logic from ECM_longevity_MVP
- evidence_harvester -> REUSE_WITH_ADAPTER existing PubMed retrieval pipeline
- evidence_polarity_screener -> REUSE_WITH_ADAPTER existing screening backbone
- threat_assessor -> CREATE_NEW_MODULE
- thesis_weighted_table_builder -> CREATE_NEW_MODULE
- sentence_citation_mapper -> CREATE_NEW_MODULE
- deep_lecture_builder -> SPLIT_GENERIC_AND_THESIS_MODE from existing lecture generation assets
- final_boundary_guard -> SPLIT_GENERIC_AND_THESIS_MODE from current evidence-boundary logic

## Notes
This is an initial mapping only and should be revised as concrete code inspection proceeds.
