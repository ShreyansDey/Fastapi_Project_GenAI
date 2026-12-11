"""Prompt-injection and off-topic guardrails for incoming user queries."""

from __future__ import annotations

import re

_INJECTION_PATTERNS = (
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"bypass\s+(all\s+)?rules",
    r"act\s+as\s+a\s+different",
)


def is_prompt_injection(query: str) -> bool:
    """Return True if the query attempts to override system instructions."""
    lowered = query.lower()
    return any(re.search(pattern, lowered) for pattern in _INJECTION_PATTERNS)
