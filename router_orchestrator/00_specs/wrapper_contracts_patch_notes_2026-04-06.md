# Wrapper Contracts Patch Notes — 2026-04-06

## Review result
This is good and should be applied.
The strongest additions are:
- run versioning for retry isolation
- timeout-safe wrapper semantics
- explicit artifact manifest schema
- downstream_injection_key and structured handoff mapping support

## Why it fits our current system
Our current wrapper layer is still minimal.
It already has:
- output_dir
- log_dir
- artifact manifest concept
- standard result envelope

This patch upgrades those into a real retry-safe and handoff-safe wrapper contract.

## Immediate project-local priority
1. switch wrapper execution to run-scoped directories
2. add manifest schema with downstream_injection_key
3. mark timeout and incomplete artifacts explicitly
4. keep old artifacts preserved but never auto-reuse them without orchestrator choice

## Conclusion
Accepted for implementation.
