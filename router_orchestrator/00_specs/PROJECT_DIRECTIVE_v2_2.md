# PROJECT DIRECTIVE v2.2

Mode Router & Dual-Engine Orchestration
For ECM_longevity_MVP / Phase 07

Core mission:
Build the front-end orchestration layer that classifies user input by intent, routes it to the correct engine, preserves traceable reasoning, supports source-policy control, and bridges exploration outputs into thesis candidates when appropriate.

Supported top-level modes:
- thesis_mode
- exploration_mode
- broad_review_mode

Important rule:
The router must not fabricate a thesis merely because the thesis engine exists.
That is a failure.

New required modules:
- mode_router.py
- source_policy_router.py
- job_spec_builder.py
- candidate_thesis_adapter.py
- output_contract_registry.py

## Supported mode contracts
### thesis_mode
Routing target:
- deep_thesis_builder
Primary outputs:
- weighted evidence table
- advocacy lecture script
- sentence-cited lecture
- boundary guard report

### exploration_mode
Routing target:
- exploration_mapper
Primary outputs:
- trend mapping report
- signal-vs-noise report
- cluster map
- timeline/trend outputs if available
- candidate theses for deeper follow-up

### broad_review_mode
Routing target:
- broad_review_builder or legacy lecture-forging/editorial pipeline
Primary outputs:
- balanced outline
- broad review script
- optional references pack

## Mixed input handling
Mixed requests must be decomposed into stages rather than collapsed into a single confused mode.
Example:
- run exploration_mapper
- extract candidate theses
- rank candidates
- prepare thesis handoff package

## Required exploration mode upgrades
- connect to mode_router
- connect to source_policy_router
- standardize input/output contracts
- improve topic/title normalization
- preserve source-tier separation
- improve cluster labeling quality
- emit thesis-handoff-ready candidate outputs

## Required broad review mode rule
Broad Review Mode must remain review-like.
It must not inherit deep-thesis advocacy structure unless explicitly requested.
