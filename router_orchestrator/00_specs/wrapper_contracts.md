# Wrapper Contracts

## 0. Purpose
This document fixes:
1. wrapper common input schema
2. wrapper common output schema
3. artifact manifest rules
4. retry / resume idempotency rules
5. upstream artifact to downstream payload injection contract

## Standard Wrapper Input Contract
- request_id
- job_id
- subjob_id
- engine_name
- mode
- goal
- input_text
- normalized_topic
- source_policy
- run_dir
- output_dir
- log_dir
- artifact_manifest_path
- payload_inputs
- expected_outputs
- execution_constraints

## Standard Wrapper Output Contract
- ok
- engine_name
- job_id
- subjob_id
- status
- summary
- produced_artifacts
- artifact_manifest_path
- stdout_log_path
- stderr_log_path
- error_code
- error_message

## Directory isolation rule
Recommended runtime structure:
- jobs/{job_id}/subjobs/{subjob_id}/runs/run_01/
- jobs/{job_id}/subjobs/{subjob_id}/runs/run_02/

Retry must use run versioning rather than reusing the same output directory.

## Timeout-safe rule
Timeout must not be treated as success.
Timeout should return:
- ok = false
- status = failed_retryable
- error_code = SUBJOB_TIMEOUT
Partial artifacts must be marked incomplete in manifest.

## Artifact manifest contract
Required top fields:
- request_id
- job_id
- subjob_id
- run_id
- engine_name
- created_at
- status
- artifacts

Artifact-level required fields:
- artifact_id
- artifact_type
- path
- required_for_downstream
- incomplete
- downstream_injection_key

## Handoff payload mapping contract
Supported mapping levels:
- path injection
- raw content injection
- structured field injection

Structured artifacts may additionally declare:
- json_pointer
- source_key
- field_map

## Rules
- Every engine must return ok, status, artifacts.
- Empty artifacts must still be explicit as [].
- Failure must still use standard error schema.
- Raw logs stay in files, not in job state.
- Downstream wrappers must not guess filenames; they consume manifest + payload contract.
