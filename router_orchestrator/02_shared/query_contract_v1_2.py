#!/usr/bin/env python3
"""Ranked Bucketed JSON Schema v1.2 contract constants."""

ALLOWED_THESIS_TYPES = {
    "mechanism_thesis",
    "comparison_thesis",
    "safety_thesis",
    "general_thesis",
}

ALLOWED_PRIORITY_REASONS = {
    "direct thesis match",
    "high mechanistic yield",
    "strong search specificity",
    "counter-hypothesis coverage",
    "proxy evidence value",
    "recent framing",
    "creative plausible bridge",
}

REQUIRED_BUCKETS = (
    "queries_core",
    "queries_mechanism",
    "queries_counter",
    "queries_proxy",
    "queries_trend",
    "queries_creative_bridge",
)

REQUIRED_METADATA_FIELDS = (
    "generator",
    "style",
    "domain",
)

REQUIRED_TOP_LEVEL_FIELDS = (
    "main_thesis",
    "thesis_type",
    *REQUIRED_BUCKETS,
    "metadata",
)
