#!/usr/bin/env python3
"""Validator for Ranked Bucketed JSON Schema v1.2."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from query_contract_v1_2 import (
    ALLOWED_PRIORITY_REASONS,
    ALLOWED_THESIS_TYPES,
    REQUIRED_BUCKETS,
    REQUIRED_METADATA_FIELDS,
    REQUIRED_TOP_LEVEL_FIELDS,
)


@dataclass
class ValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)


def _is_blank_string(value: Any) -> bool:
    return not isinstance(value, str) or not value.strip()


def _validate_metadata(metadata: Any) -> list[str]:
    errors: list[str] = []

    if not isinstance(metadata, dict):
        return ["metadata must be an object"]

    for field_name in REQUIRED_METADATA_FIELDS:
        if field_name not in metadata:
            errors.append(f"metadata missing required field: {field_name}")
        elif _is_blank_string(metadata[field_name]):
            errors.append(f"metadata.{field_name} must be a non-blank string")

    return errors


def _validate_bucket(name: str, bucket: Any) -> list[str]:
    errors: list[str] = []

    if not isinstance(bucket, list):
        return [f"{name} must be a list"]

    ranks: list[int] = []
    seen_ranks: set[int] = set()

    for idx, item in enumerate(bucket):
        item_path = f"{name}[{idx}]"
        if not isinstance(item, dict):
            errors.append(f"{item_path} must be an object")
            continue

        rank = item.get("rank")
        query = item.get("query")
        priority_reason = item.get("priority_reason")

        if not isinstance(rank, int):
            errors.append(f"{item_path}.rank must be an integer")
        else:
            if rank in seen_ranks:
                errors.append(f"{name} has duplicate rank: {rank}")
            seen_ranks.add(rank)
            ranks.append(rank)

        if _is_blank_string(query):
            errors.append(f"{item_path}.query must be a non-blank string")

        if priority_reason not in ALLOWED_PRIORITY_REASONS:
            errors.append(
                f"{item_path}.priority_reason must be one of: {sorted(ALLOWED_PRIORITY_REASONS)}"
            )

    if ranks:
        expected = list(range(1, len(ranks) + 1))
        actual = sorted(ranks)
        if actual != expected:
            errors.append(
                f"{name} ranks must be consecutive starting at 1, got {actual}"
            )

    return errors


def validate_ranked_bucketed_query_contract(payload: dict[str, Any]) -> ValidationResult:
    errors: list[str] = []

    if not isinstance(payload, dict):
        return ValidationResult(valid=False, errors=["payload must be an object"])

    for field_name in REQUIRED_TOP_LEVEL_FIELDS:
        if field_name not in payload:
            errors.append(f"missing required field: {field_name}")

    if "main_thesis" in payload and _is_blank_string(payload.get("main_thesis")):
        errors.append("main_thesis must be a non-blank string")

    thesis_type = payload.get("thesis_type")
    if thesis_type not in ALLOWED_THESIS_TYPES:
        errors.append(
            f"thesis_type must be one of: {sorted(ALLOWED_THESIS_TYPES)}"
        )

    if "metadata" in payload:
        errors.extend(_validate_metadata(payload["metadata"]))

    for bucket_name in REQUIRED_BUCKETS:
        if bucket_name in payload:
            errors.extend(_validate_bucket(bucket_name, payload[bucket_name]))

    return ValidationResult(valid=not errors, errors=errors)
