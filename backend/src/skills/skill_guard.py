"""
Skill guard — validates skill content before it can be saved.

Rejects skills that embed actual rate data (insurance compliance).
Skills must be format rules only: column positions, header patterns, transforms.
"""

from __future__ import annotations

import re

REJECT_PATTERNS: list[tuple[str, str]] = [
    (r"\d+\.\d{4,}", "contains what looks like actual rate values (4+ decimal places)"),
    (r"(?i)rate\s*id\s*[:=]\s*\w{3,}", "contains a hardcoded Rate ID"),
    (r"(?i)carrier\s*code\s*[:=]\s*[A-Z]{3,}", "contains a hardcoded carrier code"),
    (r"(?i)table\s+\d+\s+row\s+\d+\s+col", "contains row/col-level data references"),
]

REQUIRED_PATTERNS: list[tuple[str, str]] = [
    (r"(?im)^##\s*.*(trigger|detection|format|signal)", "must have a Trigger/Detection/Format section"),
    (r"(?im)^##\s*.*(column|mapping|assignment|rule)", "must describe column rules or mappings"),
]


def validate_skill(content: str) -> tuple[bool, str]:
    """Return (True, 'ok') if valid, or (False, reason) if rejected."""
    if not content or not content.strip():
        return False, "Rejected: empty content"

    for pattern, reason in REJECT_PATTERNS:
        if re.search(pattern, content):
            return False, f"Rejected: {reason}"

    for pattern, reason in REQUIRED_PATTERNS:
        if not re.search(pattern, content):
            return False, f"Rejected: {reason}"

    return True, "ok"
