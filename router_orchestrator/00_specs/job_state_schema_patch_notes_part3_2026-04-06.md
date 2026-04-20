# Job State Schema Patch Notes Part 3 — 2026-04-06

## Review result
This is another good hardening step.
It improves consistency between:
- counters and actual subjob registry
- status lists and known subjob ids
- workflow terminal state and termination payload
- load/dump behavior for state files

## Why it fits our current system
Our current runtime already stores:
- total_subjobs_spawned
- completed/pending/failed/skipped lists
- workflow_status
- termination_reason

So these validation rules directly target real state drift risks we already have.

## Strongest additions
1. `counters.total_subjobs_spawned == len(subjobs)` consistency rule
2. status list ids must all exist in subjobs
3. terminal workflow states must carry explicit termination payload
4. atomic state dump helper

## Recommended adaptation
- keep local validator style
- add helper functions that enforce atomic save
- expand current `save_state()` to use atomic write
- validate counters/status-list/termination coherence on load

## Important local note
We are still using lightweight project-local contracts, not full pydantic runtime replacement.
So we should implement the same logic in our current local validation layer first.

## Conclusion
Accepted and useful for immediate incremental integration.
