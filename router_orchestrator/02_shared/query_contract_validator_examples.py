#!/usr/bin/env python3
"""Example payloads for Ranked Bucketed JSON Schema v1.2 validator."""

VALID_EXAMPLE = {
    "main_thesis": "hADM-derived matrikines may have beneficial anti-aging effects",
    "thesis_type": "mechanism_thesis",
    "queries_core": [
        {
            "rank": 1,
            "query": "hADM-derived matrikines anti-aging effects",
            "priority_reason": "direct thesis match",
        }
    ],
    "queries_mechanism": [
        {
            "rank": 1,
            "query": "ECM degradation fragments signaling repair recruitment",
            "priority_reason": "high mechanistic yield",
        },
        {
            "rank": 2,
            "query": "matrikine-induced fibroblast rejuvenation",
            "priority_reason": "high mechanistic yield",
        },
    ],
    "queries_counter": [
        {
            "rank": 1,
            "query": "adverse inflammatory response to matrikine fragments",
            "priority_reason": "counter-hypothesis coverage",
        }
    ],
    "queries_proxy": [],
    "queries_trend": [
        {
            "rank": 1,
            "query": "senescence modulation via extracellular matrix components",
            "priority_reason": "recent framing",
        }
    ],
    "queries_creative_bridge": [
        {
            "rank": 1,
            "query": "matrisome-driven regenerative microenvironment",
            "priority_reason": "creative plausible bridge",
        }
    ],
    "metadata": {
        "generator": "nanobot",
        "style": "exploratory",
        "domain": "regenerative medicine",
    },
}

INVALID_EXAMPLE = {
    "main_thesis": "   ",
    "thesis_type": "mechanism",
    "queries_core": [
        {"rank": 2, "query": "   ", "priority_reason": "wrong label"},
        {"rank": 2, "query": "valid query text", "priority_reason": "direct thesis match"},
    ],
    "queries_mechanism": [],
    "queries_counter": [],
    "queries_proxy": [],
    "queries_trend": [],
    "metadata": {"generator": "nanobot", "style": "", "domain": "regenerative medicine"},
}
