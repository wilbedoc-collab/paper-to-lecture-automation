# Module Mapping

## Front-end orchestration modules
- mode_router.py
- source_policy_router.py
- job_spec_builder.py

## Shared modules
- candidate_thesis_adapter.py
- output_contract_registry.py
- topic_normalizer_shared.py

## Downstream targets
- deep_thesis_builder -> thesis_foundry
- exploration_mapper -> exploration_mapper
- broad_review_builder -> legacy lecture-forging / broad review wrapper

## Current status
Initial mapping recorded. Mixed-mode and bridge integration still pending.
