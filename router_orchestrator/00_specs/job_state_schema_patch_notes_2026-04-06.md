# Job State Schema Patch Notes — 2026-04-06

## Review result
This extension is good and should be adopted incrementally.
It improves three areas that matter for our current orchestration runtime:

1. lock validity becomes stronger
2. subjob state becomes much more explicit
3. job_state gains created/updated/checkpoint timestamps and schema versioning

## Most relevant additions for our current system
- `lock_acquired_at` and `lock_expires_at` become mandatory when a lock is acquired
- `Artifacts`, `Termination`, and `Audit` submodels separate concerns cleanly
- `Subjob` model now carries:
  - retry / fallback / escalation / engine hop counters
  - required vs optional upstream artifacts
  - produced artifacts
  - failure_code and failure_message
  - timestamp consistency validation
  - handoff contract validation
- `JobState` gets schema_version plus created_at / updated_at / checkpoint timestamps

## Recommended adaptation path
Phase 1:
- keep current dataclass validator style for compatibility
- extend `state_contracts.py` with the new submodels and validation rules
- do not replace runtime JSON layout radically

Phase 2:
- evolve `job_state.json` and `subjob_state_*.json` toward this schema
- make lock acquisition always write both acquired_at and expires_at
- require `failure_code` for failed/skipped subjobs

## Conclusion
Accepted for implementation in project-local form.
