# Handoff Resolver Patch Notes — 2026-04-06

## Review result
This patch is correct and should be adopted.
It solves a real contract mismatch risk in mixed mode v1:
- exploration may emit multiple candidate theses
- thesis_foundry v1 should receive exactly one selected candidate

## Why it fits our system
Our current exploration wrapper already emits candidate_seed_claims.json plus manifest metadata.
Our current handoff_resolver already reads downstream_injection_key and json_pointer.
So the natural next step is to add:
- selection_policy
- value_type
- top_1 enforcement

## Core rule to adopt
In mixed mode v1, thesis handoff must be singular.
The resolver must not pass the full candidate array downstream when the contract says top_1.

## Immediate implementation target
- extend manifest schema support
- extend handoff_resolver to support top_1
- raise CONTRACT_MISMATCH or PAYLOAD_EMPTY on invalid selection
- keep ranking responsibility upstream, selection responsibility in resolver

## Conclusion
Accepted for immediate implementation.
