# Job State Schema Review — 2026-04-06

## Review result
The proposed pydantic-style schema direction is good and fits the current Phase 07 hardening work.
It is especially aligned with:
- explicit workflow status values
- explicit subjob status values
- explicit failure codes
- handoff contract validation
- counters with hard limits
- lock metadata with validation

## Why it fits our situation
1. Current router_orchestrator already has:
- job_state.json
- checkpoint_history.jsonl
- subjob state files
- execution policy with hard limits, lock, timeout, fallback/escalation separation

2. This schema would give a stricter typed contract for those files instead of leaving them as loosely structured JSON.

3. It matches the user's requirement that orchestration runtime be checkpointable, resume-capable, and policy-bounded.

## Recommended adaptation for our project
- Keep the current JSON file layout as-is.
- Add a separate validator/contract module rather than rewriting the runtime around pydantic immediately.
- Translate the proposed enums and submodels into a project-local schema module that validates:
  - job_state.json
  - subjob_state_<job_id>.json
  - mixed job handoff contract objects

## Immediate implementation recommendation
Phase 1:
- create a local `state_contracts.py` file in `router_orchestrator/`
- encode the enums and core models in a lightweight way that matches the existing runtime
- use it first as validation support, not as a full runtime dependency inversion

Phase 2:
- wire `execution_controller.py` to validate state before save/load
- validate mixed job plan handoff contracts before dispatch

## Important project-local adjustments
- Use `from __future__ import annotations` (double underscore form), not `from future import annotations`.
- Our current runtime stores timestamps as ISO strings; validators should accept that representation or normalize it.
- The schema should reflect current project terms such as:
  - `failed_controlled`
  - `partial_success`
  - `blocked_missing_dependency`
  - `interrupted_resumeable`
- The hard limits in `Counters` already match current execution policy and should be preserved.

## Conclusion
This is worth adopting.
The best fit for our current system is:
- review accepted
- adapt into project-local state contracts
- integrate incrementally as validation layer first
