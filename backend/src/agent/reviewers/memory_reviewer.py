"""
Background Memory Reviewer — updates CONTEXT.md (Layer 1 hot memory) after session.

Hermes pattern: hard-capped hot memory, curated not dumped.
This reviewer reads the session outcome, queries aggregated experience stats
from Aurora, and rewrites CONTEXT.md with current knowledge — all without LLM.

CONTEXT.md is capped at 2000 characters. When it exceeds the cap, the oldest
"Recent Learnings" entries are trimmed to make room.

Runs as a direct function call (no LLM needed), triggered as asyncio.create_task.
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from src.db.connection import execute_query

logger = logging.getLogger(__name__)

CONTEXT_MD_PATH = Path(__file__).resolve().parent.parent.parent / "skills" / "CONTEXT.md"
MAX_CONTEXT_CHARS = 2000
MAX_RECENT_LEARNINGS = 5


async def run_memory_reviewer(session_summary: dict[str, Any]) -> None:
    """
    Update CONTEXT.md with aggregated knowledge from Aurora skill_experiences.

    This is NOT an LLM call — it's a structured query + template render.
    Fast, cheap, deterministic.
    """
    try:
        format_stats = await _get_format_stats()
        recent_corrections = await _get_recent_corrections()
        drift_alerts = await _get_active_drift_alerts()
        top_users = await _get_top_users()
        content = _render_context(format_stats, recent_corrections, drift_alerts, top_users)

        if len(content) > MAX_CONTEXT_CHARS:
            content = _trim_to_cap(content)

        CONTEXT_MD_PATH.write_text(content, encoding="utf-8")
        logger.info("Memory reviewer: CONTEXT.md updated (%d chars)", len(content))

    except Exception:
        logger.exception("Memory reviewer failed (non-fatal, session unaffected)")


async def _get_format_stats() -> list[dict]:
    """Aggregate session count and avg corrections per format."""
    return await execute_query(
        """
        SELECT
            format_guess,
            COUNT(*) as session_count,
            ROUND(AVG(CASE WHEN outcome = 'corrected' THEN 1.0 ELSE 0.0 END), 2) as correction_rate
        FROM skill_experiences
        WHERE format_guess IS NOT NULL
        GROUP BY format_guess
        ORDER BY COUNT(*) DESC
        LIMIT 15
        """
    )


async def _get_recent_corrections() -> list[dict]:
    """Get the last N correction details for Recent Learnings section."""
    return await execute_query(
        """
        SELECT
            format_guess,
            corrections,
            created_at::text
        FROM skill_experiences
        WHERE outcome = 'corrected' AND corrections != '{}'
        ORDER BY created_at DESC
        LIMIT $1
        """,
        (MAX_RECENT_LEARNINGS,),
    )


async def _get_active_drift_alerts() -> list[dict]:
    """Get unresolved drift alerts for the Drift Alerts section."""
    return await execute_query(
        """
        SELECT format_name, alert_type, severity, metric_value, created_at::text
        FROM drift_alerts
        WHERE resolved = FALSE
        ORDER BY
            CASE severity WHEN 'critical' THEN 0 WHEN 'warning' THEN 1 ELSE 2 END,
            created_at DESC
        LIMIT 5
        """
    )


async def _get_top_users() -> list[dict]:
    """Get top active users for the User Activity section."""
    return await execute_query(
        """
        SELECT user_id, display_name, session_count, preferred_formats, last_seen_at::text
        FROM user_preferences
        WHERE user_id IS NOT NULL
        ORDER BY session_count DESC
        LIMIT 5
        """
    )


def _render_context(
    format_stats: list[dict],
    recent_corrections: list[dict],
    drift_alerts: list[dict] | None = None,
    top_users: list[dict] | None = None,
) -> str:
    """Render CONTEXT.md from structured data."""
    now = datetime.utcnow().strftime("%Y-%m-%d")

    lines = [
        "# Agent Context",
        f"_Auto-maintained by Memory Reviewer. Last updated: {now}_",
        "",
        "## Known Formats (sessions / correction rate)",
    ]

    if format_stats:
        for row in format_stats:
            fmt = row.get("format_guess", "unknown")
            count = row.get("session_count", 0)
            rate = row.get("correction_rate", 0)
            marker = ""
            if isinstance(rate, (int, float)) and rate > 0.5:
                marker = " <- still learning"
            lines.append(f"- {fmt}: {count} sessions, {rate} correction rate{marker}")
    else:
        lines.append("No sessions recorded yet.")

    if drift_alerts:
        lines.append("")
        lines.append("## Drift Alerts")
        severity_icon = {"critical": "!!!", "warning": "!!", "info": "!"}
        for alert in drift_alerts:
            icon = severity_icon.get(alert.get("severity", "info"), "!")
            lines.append(
                f"- [{icon}] {alert['format_name']}: {alert['alert_type']} "
                f"(metric={alert.get('metric_value', '?'):.2f})"
            )

    lines.append("")
    lines.append("## Recent Learnings (last 5 sessions)")

    if recent_corrections:
        for row in recent_corrections:
            date = str(row.get("created_at", ""))[:10]
            fmt = row.get("format_guess", "?")
            corrections = row.get("corrections", {})
            if isinstance(corrections, str):
                import json
                try:
                    corrections = json.loads(corrections)
                except (json.JSONDecodeError, TypeError):
                    corrections = {"note": corrections}
            summary = str(corrections.get("correction", corrections))[:120]
            lines.append(f"- {date}: {fmt} — {summary}")
    else:
        lines.append("None yet.")

    lines.append("")
    if top_users:
        lines.append("## Active Users")
        for user in top_users:
            name = user.get("display_name") or user.get("user_id", "?")
            count = user.get("session_count", 0)
            fmts = user.get("preferred_formats") or []
            fmt_str = ", ".join(fmts[:3]) if fmts else "—"
            lines.append(f"- {name}: {count} sessions, formats: {fmt_str}")
    else:
        lines.append("## Active Users")
        lines.append("None recorded yet.")
    lines.append("")

    return "\n".join(lines)


def _trim_to_cap(content: str) -> str:
    """Remove oldest Recent Learnings entries until under MAX_CONTEXT_CHARS."""
    lines = content.split("\n")
    learnings_start = None
    learnings_end = None

    for i, line in enumerate(lines):
        if line.startswith("## Recent Learnings"):
            learnings_start = i + 1
        elif learnings_start and line.startswith("## "):
            learnings_end = i
            break

    if learnings_start and learnings_end:
        learning_lines = [l for l in lines[learnings_start:learnings_end] if l.startswith("- ")]
        while len("\n".join(lines)) > MAX_CONTEXT_CHARS and learning_lines:
            learning_lines.pop(0)
            lines = (
                lines[:learnings_start]
                + learning_lines
                + ([""] if not learning_lines else [])
                + lines[learnings_end:]
            )

    result = "\n".join(lines)
    if len(result) > MAX_CONTEXT_CHARS:
        result = result[:MAX_CONTEXT_CHARS]
    return result
