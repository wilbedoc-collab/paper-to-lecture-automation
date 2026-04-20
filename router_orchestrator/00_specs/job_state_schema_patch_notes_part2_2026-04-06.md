# Job State Schema Patch Notes Part 2 — 2026-04-06

## Review result
This extension is also worth adopting.
It turns JobState from a loose runtime summary into a much stricter orchestration document with:
- input semantics
- normalized routing semantics
- explicit subjob registry
- dependency graph integrity validation
- current/next dispatch pointer validation
- engine path traceability

## Best fit for our current system
Adopt incrementally in project-local form, the same way we handled the prior patch:
1. keep runtime JSON files
2. extend `state_contracts.py`
3. validate more aggressively before save/load
4. gradually evolve `job_state.json` fields rather than replacing the whole runtime at once

## Most useful additions right now
- input_text
- normalized_topic
- detected_mode
- mode_confidence
- matched_rules
- source_policy
- target_workflow_type
- subjobs list with capped length
- engine_path
- counters / active_lock / artifacts / termination / audit nesting
- dependency graph consistency checks

## Immediate implementation recommendation
- add these fields to the local `JobStateContract`
- add structural validation helpers for dependency graph / current pointer / next pointer
- do not wait for full pydantic adoption to get the value of the schema logic

## Conclusion
Accepted for incremental implementation.
