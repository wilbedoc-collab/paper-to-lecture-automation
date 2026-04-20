#!/usr/bin/env python3
from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional


class WorkflowStatus(str, Enum):
    PENDING = 'pending'
    RUNNING = 'running'
    SUCCESS = 'success'
    PARTIAL_SUCCESS = 'partial_success'
    FAILED_CONTROLLED = 'failed_controlled'
    FAILED_TERMINAL = 'failed_terminal'
    ABORTED_POLICY = 'aborted_policy'
    BLOCKED_MISSING_DEPENDENCY = 'blocked_missing_dependency'
    INTERRUPTED_RESUMEABLE = 'interrupted_resumeable'


class Mode(str, Enum):
    EXPLORATION = 'exploration_mode'
    CANDIDATE_THESIS = 'candidate_thesis_mode'
    THESIS = 'thesis_mode'
    BROAD_REVIEW = 'broad_review_mode'
    MIXED = 'mixed_mode'
    UNKNOWN = 'unknown_mode'


class SourcePolicy(str, Enum):
    PUBMED_ONLY = 'pubmed_only'
    BROAD_SOURCES = 'broad_sources'
    SAFE_FALLBACK_SOURCES = 'safe_fallback_sources'
    UNKNOWN = 'unknown_source_policy'


class WorkflowType(str, Enum):
    SEQUENTIAL = 'sequential'
    LOGICAL_PARALLEL_SEQUENTIAL_RUNTIME = 'logical_parallel_sequential_runtime'
    PRIMARY_SECONDARY = 'primary_secondary'


class SubjobStatus(str, Enum):
    PENDING = 'pending'
    RUNNING = 'running'
    INTERRUPTED_RESUMEABLE = 'interrupted_resumeable'
    SUCCEEDED = 'succeeded'
    FAILED_RETRYABLE = 'failed_retryable'
    FAILED_ESCALATABLE = 'failed_escalatable'
    FAILED_TERMINAL = 'failed_terminal'
    SKIPPED_DEPENDENCY_MISSING = 'skipped_dependency_missing'
    COMPLETED_WITH_FALLBACK = 'completed_with_fallback'


class FailureCode(str, Enum):
    ENGINE_UNAVAILABLE = 'ENGINE_UNAVAILABLE'
    PAYLOAD_MISSING = 'PAYLOAD_MISSING'
    PAYLOAD_EMPTY = 'PAYLOAD_EMPTY'
    CONTRACT_MISMATCH = 'CONTRACT_MISMATCH'
    HARD_LIMIT_EXCEEDED = 'HARD_LIMIT_EXCEEDED'
    CIRCULAR_HANDOFF = 'CIRCULAR_HANDOFF'
    DISALLOWED_MISROUTE = 'DISALLOWED_MISROUTE'
    SUBJOB_TIMEOUT = 'SUBJOB_TIMEOUT'
    WORKFLOW_TIMEOUT = 'WORKFLOW_TIMEOUT'
    CONCURRENT_EXECUTION_DETECTED = 'CONCURRENT_EXECUTION_DETECTED'
    STALE_LOCK_RECOVERY_FAILED = 'STALE_LOCK_RECOVERY_FAILED'
    MISSING_REQUIRED_DEPENDENCY = 'MISSING_REQUIRED_DEPENDENCY'


class MissingPayloadBehavior(str, Enum):
    FAILED_CONTROLLED = 'failed_controlled'
    BLOCKED_MISSING_DEPENDENCY = 'blocked_missing_dependency'


@dataclass
class HandoffContract:
    required: bool
    missing_payload_behavior: MissingPayloadBehavior
    from_subjob: Optional[str] = None
    to_subjob: Optional[str] = None


@dataclass
class Counters:
    total_subjobs_spawned: int = 0
    orchestration_depth: int = 0
    total_engine_hops: int = 0
    total_retries_across_workflow: int = 0
    total_fallback_events: int = 0
    total_escalations: int = 0

    def validate(self):
        assert 0 <= self.total_subjobs_spawned <= 5
        assert 0 <= self.orchestration_depth <= 4
        assert 0 <= self.total_engine_hops <= 6
        assert 0 <= self.total_retries_across_workflow <= 4
        assert 0 <= self.total_fallback_events <= 2
        assert self.total_escalations >= 0


@dataclass
class ActiveLock:
    lock_required: bool
    lock_acquired: bool
    lock_file_path: Optional[str] = None
    lock_owner: Optional[str] = None
    lock_acquired_at: Optional[str] = None
    lock_expires_at: Optional[str] = None

    def validate(self):
        if self.lock_required and self.lock_acquired:
            if not self.lock_file_path:
                raise ValueError('lock_file_path is required when lock is acquired')
            if not self.lock_owner:
                raise ValueError('lock_owner is required when lock is acquired')
            if not self.lock_acquired_at:
                raise ValueError('lock_acquired_at is required when lock is acquired')
            if not self.lock_expires_at:
                raise ValueError('lock_expires_at is required when lock is acquired')
            if self.lock_expires_at <= self.lock_acquired_at:
                raise ValueError('lock_expires_at must be later than lock_acquired_at')


@dataclass
class Artifacts:
    preserved_outputs: List[str] = field(default_factory=list)
    latest_output_paths: Dict[str, str] = field(default_factory=dict)


@dataclass
class Termination:
    final_status: Optional[WorkflowStatus] = None
    termination_reason: Optional[str] = None


@dataclass
class Audit:
    last_transition: Optional[str] = None
    notes: List[str] = field(default_factory=list)
    error_traceback: Optional[str] = None


@dataclass
class SubjobContract:
    job_id: str
    mode: Mode
    target_engine: str
    status: SubjobStatus
    goal: str
    handoff_contract: HandoffContract
    depends_on: List[str] = field(default_factory=list)
    retry_count: int = 0
    fallback_count: int = 0
    escalation_count: int = 0
    engine_hop_count: int = 0
    input_payload_mapping: Dict[str, str] = field(default_factory=dict)
    required_upstream_artifacts: List[str] = field(default_factory=list)
    optional_upstream_artifacts: List[str] = field(default_factory=list)
    produced_artifacts: List[str] = field(default_factory=list)
    started_at: Optional[str] = None
    ended_at: Optional[str] = None
    failure_code: Optional[FailureCode] = None
    failure_message: Optional[str] = None
    termination_reason: Optional[str] = None

    def validate(self):
        failed_statuses = {
            SubjobStatus.FAILED_RETRYABLE,
            SubjobStatus.FAILED_ESCALATABLE,
            SubjobStatus.FAILED_TERMINAL,
            SubjobStatus.SKIPPED_DEPENDENCY_MISSING,
        }
        if self.started_at and self.ended_at and self.ended_at < self.started_at:
            raise ValueError('ended_at cannot be earlier than started_at')
        if self.status in failed_statuses and self.failure_code is None:
            raise ValueError('failure_code is required for failed/skipped subjob states')
        overlap = set(self.required_upstream_artifacts) & set(self.optional_upstream_artifacts)
        if overlap:
            raise ValueError(f'Artifacts cannot be both required and optional: {sorted(overlap)}')
        if self.depends_on and self.handoff_contract.required:
            if not self.required_upstream_artifacts and not self.input_payload_mapping:
                raise ValueError('Dependent subjob with required handoff must declare required_upstream_artifacts or input_payload_mapping')


@dataclass
class JobStateContract:
    request_id: str
    workflow_status: WorkflowStatus
    resume_supported: bool
    schema_version: str = '1.1'
    input_text: str = ''
    normalized_topic: str = ''
    detected_mode: Optional[Mode] = None
    mode_confidence: float = 0.0
    matched_rules: List[str] = field(default_factory=list)
    source_policy: Optional[SourcePolicy] = None
    target_workflow_type: Optional[WorkflowType] = None
    parent_request_id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    last_checkpoint_at: Optional[str] = None
    current_subjob_id: Optional[str] = None
    next_dispatch_candidate: Optional[str] = None
    completed_subjobs: List[str] = field(default_factory=list)
    pending_subjobs: List[str] = field(default_factory=list)
    failed_subjobs: List[str] = field(default_factory=list)
    skipped_subjobs: List[str] = field(default_factory=list)
    subjobs: List[dict] = field(default_factory=list)
    dependency_graph: Dict[str, List[str]] = field(default_factory=dict)
    input_payload_mapping: Dict[str, dict] = field(default_factory=dict)
    produced_artifacts: List[str] = field(default_factory=list)
    engine_path: List[str] = field(default_factory=list)
    counters: Optional[dict] = None
    active_lock: Optional[dict] = None
    artifacts: Optional[dict] = None
    termination: Optional[dict] = None
    audit: Optional[dict] = None
    termination_reason: Optional[str] = None


def validate_job_state_dict(d: dict) -> None:
    required = ['request_id', 'workflow_status', 'resume_supported']
    for k in required:
        if k not in d:
            raise ValueError(f'missing required field: {k}')
    if d.get('schema_version') and d['schema_version'] != '1.1':
        raise ValueError("schema_version must be '1.1'")
    workflow_status = WorkflowStatus(d['workflow_status'])
    if 'detected_mode' in d and d['detected_mode'] is not None:
        Mode(d['detected_mode'])
    if 'source_policy' in d and d['source_policy'] is not None:
        SourcePolicy(d['source_policy'])
    if 'target_workflow_type' in d and d['target_workflow_type'] is not None:
        WorkflowType(d['target_workflow_type'])
    if 'mode_confidence' in d:
        mc = d['mode_confidence']
        if not (0.0 <= mc <= 1.0):
            raise ValueError('mode_confidence must be between 0.0 and 1.0')

    subjobs = d.get('subjobs', [])
    ids = [s.get('job_id') for s in subjobs if isinstance(s, dict)]
    duplicates = {x for x in ids if x is not None and ids.count(x) > 1}
    if duplicates:
        raise ValueError(f'Duplicate subjob IDs found: {sorted(duplicates)}')
    valid_ids = set(ids)

    counters = d.get('counters')
    if isinstance(counters, dict) and 'total_subjobs_spawned' in counters:
        if counters['total_subjobs_spawned'] != len(subjobs):
            raise ValueError('counters.total_subjobs_spawned must equal len(subjobs)')

    for list_name in ['completed_subjobs', 'pending_subjobs', 'failed_subjobs', 'skipped_subjobs']:
        unknown = [i for i in d.get(list_name, []) if i not in valid_ids]
        if unknown:
            raise ValueError(f'{list_name} contains unknown subjob IDs: {unknown}')

    for field_name in ['current_subjob_id', 'next_dispatch_candidate']:
        field_value = d.get(field_name)
        if field_value is not None and valid_ids and field_value not in valid_ids:
            raise ValueError(f'{field_name} references unknown subjob_id: {field_value}')

    dep_graph = d.get('dependency_graph', {})
    for job_id, deps in dep_graph.items():
        if valid_ids and job_id not in valid_ids:
            raise ValueError(f'dependency_graph contains unknown job_id: {job_id}')
        unknown = [x for x in deps if x not in valid_ids]
        if unknown:
            raise ValueError(f'dependency_graph for {job_id} contains unknown dependencies: {unknown}')

    subjob_dep_map = {}
    for s in subjobs:
        if not isinstance(s, dict):
            continue
        deps = s.get('depends_on', []) or []
        unknown = [x for x in deps if x not in valid_ids]
        if unknown:
            raise ValueError(f"Subjob {s.get('job_id')} depends on unknown jobs: {unknown}")
        subjob_dep_map[s.get('job_id')] = sorted(deps)
    graph_map = {k: sorted(v) for k, v in dep_graph.items()}
    for job_id, deps in subjob_dep_map.items():
        if job_id in graph_map and graph_map[job_id] != deps:
            raise ValueError(f'dependency_graph mismatch for {job_id}: graph={graph_map[job_id]} subjob.depends_on={deps}')

    terminal_statuses = {
        WorkflowStatus.SUCCESS,
        WorkflowStatus.PARTIAL_SUCCESS,
        WorkflowStatus.FAILED_CONTROLLED,
        WorkflowStatus.FAILED_TERMINAL,
        WorkflowStatus.ABORTED_POLICY,
        WorkflowStatus.BLOCKED_MISSING_DEPENDENCY,
    }
    termination = d.get('termination')
    final_status = termination.get('final_status') if isinstance(termination, dict) else None
    if workflow_status in terminal_statuses and final_status is None:
        raise ValueError('termination.final_status is required when workflow is terminal')
    if workflow_status == WorkflowStatus.RUNNING and final_status is not None:
        raise ValueError('termination.final_status must be null while workflow is running')


def load_job_state(path: str | Path) -> dict:
    d = json.loads(Path(path).read_text(encoding='utf-8'))
    validate_job_state_dict(d)
    return d


def dump_job_state_atomic(job_state: dict, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + '.tmp')
    tmp_path.write_text(json.dumps(job_state, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp_path.replace(path)
