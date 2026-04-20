# Improvement Spec v1.1 — Thesis Foundry Upgrade for Comparison-Thesis Control

Saved from user directive on 2026-04-05.

## Core problem captured
Comparison thesis can drift into proxy biology argumentation.
This is defined as thesis-target drift.

## Main upgrade goals
1. Explicitly detect comparison thesis
2. Decompose claims into core / bridge / proxy layers
3. Force comparison-axis queries
4. Separate direct comparison support from proxy support in weighting
5. Check thesis-target alignment in drafting and guard
6. Auto-downgrade when head-to-head evidence is absent

## Key new additions
- thesis_type classification
- comparison_axis / comparator fields
- query bucket split: core comparison / comparison-counter / proxy-support
- screening fields: evidence_role, comparison_relevance, directness_to_core_claim, bridge_support_type, proxy_only_flag
- challenge taxonomy additions including head_to_head_absence
- weighting split: core direct / bridge / proxy / direct counter / structural counter / contextual counter
- comparison-thesis-specific draft structure
- guard metrics: thesis_alignment_risk, comparison_axis_coverage, proxy_drift_risk, core_claim_overreach, anti_aging_extension_risk, direct_vs_proxy_support_balance
- automatic hypothetical_domain fallback when core comparison support is absent

## Immediate priority phases recorded
Phase 1: minimal mandatory upgrade
Phase 2: weighting reinforcement
Phase 3: drafting reinforcement

## Status
Spec intake saved. Implementation changes not yet applied.
