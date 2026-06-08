"""
Agent Drift Detector — Phase 3.

Compares recent correction rates (last 7 days) against historical baselines
(last 30 days) to detect three drift patterns:

1. rising_corrections — format's correction rate increased significantly
2. new_format_unhandled — format seen recently but has no matching skill
3. skill_decay — format that was working well now shows rising corrections

Runs as a background task alongside the other reviewers.
No LLM — pure SQL analytics.
"""

from __future__ import annotations

import logging
from typing import Any

from src.config import config as _config
from src.db.connection import execute_insert, execute_query

logger = logging.getLogger(__name__)

RECENT_WINDOW_DAYS = 7
BASELINE_WINDOW_DAYS = 30
DRIFT_THRESHOLD = _config.drift_threshold
MIN_SESSIONS_FOR_DRIFT = 3


async def run_drift_detection(session_summary: dict[str, Any]) -> None:
    """
    Analyze correction trends and create drift_alerts for actionable signals.
    """
    try:
        await _detect_rising_corrections()
        await _detect_new_unhandled_formats()
        await _detect_skill_decay()
    except Exception:
        logger.exception("Drift detection failed (non-fatal)")


async def _detect_rising_corrections() -> None:
    """
    Compare recent correction rate vs baseline for each format.
    Alert when recent rate exceeds baseline by DRIFT_THRESHOLD.
    """
    rows = await execute_query(
        """
        WITH baseline AS (
            SELECT
                format_guess,
                COUNT(*) AS total,
                SUM(CASE WHEN outcome = 'corrected' THEN 1 ELSE 0 END)::float / COUNT(*) AS rate
            FROM skill_experiences
            WHERE created_at > now() - ($1 * interval '1 day')
              AND format_guess IS NOT NULL
            GROUP BY format_guess
            HAVING COUNT(*) >= $2
        ),
        recent AS (
            SELECT
                format_guess,
                COUNT(*) AS total,
                SUM(CASE WHEN outcome = 'corrected' THEN 1 ELSE 0 END)::float / COUNT(*) AS rate
            FROM skill_experiences
            WHERE created_at > now() - ($3 * interval '1 day')
              AND format_guess IS NOT NULL
            GROUP BY format_guess
            HAVING COUNT(*) >= 2
        )
        SELECT
            r.format_guess,
            b.rate AS baseline_rate,
            r.rate AS recent_rate,
            r.total AS recent_sessions,
            (r.rate - b.rate) AS drift_delta
        FROM recent r
        JOIN baseline b ON r.format_guess = b.format_guess
        WHERE r.rate - b.rate > $4
        ORDER BY (r.rate - b.rate) DESC
        """,
        (BASELINE_WINDOW_DAYS, MIN_SESSIONS_FOR_DRIFT, RECENT_WINDOW_DAYS, DRIFT_THRESHOLD),
    )

    for row in rows:
        already = await _alert_exists(row["format_guess"], "rising_corrections")
        if already:
            continue

        severity = "warning" if row["drift_delta"] > 0.5 else "info"
        await execute_insert(
            """
            INSERT INTO drift_alerts
                (format_name, alert_type, severity, metric_value, metric_detail)
            VALUES ($1, 'rising_corrections', $2, $3, $4)
            """,
            (
                row["format_guess"],
                severity,
                row["drift_delta"],
                f'{{"baseline_rate": {row["baseline_rate"]:.2f}, "recent_rate": {row["recent_rate"]:.2f}, "recent_sessions": {row["recent_sessions"]}}}',
            ),
        )
        logger.info(
            "Drift alert: rising_corrections for '%s' (baseline=%.2f, recent=%.2f)",
            row["format_guess"],
            row["baseline_rate"],
            row["recent_rate"],
        )


async def _detect_new_unhandled_formats() -> None:
    """
    Find formats seen in recent sessions that have no matching skill file.
    """
    from src.agent.tools.skill_tools import list_skills

    skills = list_skills.invoke({})
    known_names = {s["name"].lower() for s in skills}

    rows = await execute_query(
        """
        SELECT format_guess, COUNT(*) AS session_count
        FROM skill_experiences
        WHERE created_at > now() - ($1 * interval '1 day')
          AND format_guess IS NOT NULL
          AND format_guess != 'unknown'
        GROUP BY format_guess
        HAVING COUNT(*) >= 2
        """,
        (RECENT_WINDOW_DAYS,),
    )

    for row in rows:
        fmt = row["format_guess"]
        if fmt.lower() in known_names or fmt.lower().replace(" ", "-") in known_names:
            continue

        already = await _alert_exists(fmt, "new_format_unhandled")
        if already:
            continue

        await execute_insert(
            """
            INSERT INTO drift_alerts
                (format_name, alert_type, severity, metric_value, metric_detail)
            VALUES ($1, 'new_format_unhandled', 'warning', $2, $3)
            """,
            (
                fmt,
                row["session_count"],
                f'{{"session_count": {row["session_count"]}}}',
            ),
        )
        logger.info("Drift alert: new_format_unhandled '%s' (%d sessions)", fmt, row["session_count"])


async def _detect_skill_decay() -> None:
    """
    Find formats that had low correction rates historically but are now trending up.
    This is different from rising_corrections — it specifically targets formats
    that were previously stable (baseline rate < 0.2).
    """
    rows = await execute_query(
        """
        WITH baseline AS (
            SELECT
                format_guess,
                SUM(CASE WHEN outcome = 'corrected' THEN 1 ELSE 0 END)::float / COUNT(*) AS rate
            FROM skill_experiences
            WHERE created_at BETWEEN now() - ($1 * interval '1 day') AND now() - ($2 * interval '1 day')
              AND format_guess IS NOT NULL
            GROUP BY format_guess
            HAVING COUNT(*) >= $3
               AND SUM(CASE WHEN outcome = 'corrected' THEN 1 ELSE 0 END)::float / COUNT(*) < 0.2
        ),
        recent AS (
            SELECT
                format_guess,
                SUM(CASE WHEN outcome = 'corrected' THEN 1 ELSE 0 END)::float / COUNT(*) AS rate,
                COUNT(*) AS total
            FROM skill_experiences
            WHERE created_at > now() - ($4 * interval '1 day')
              AND format_guess IS NOT NULL
            GROUP BY format_guess
            HAVING COUNT(*) >= 2
        )
        SELECT
            r.format_guess,
            b.rate AS old_rate,
            r.rate AS new_rate,
            r.total AS recent_sessions
        FROM recent r
        JOIN baseline b ON r.format_guess = b.format_guess
        WHERE r.rate > 0.4
        """,
        (BASELINE_WINDOW_DAYS, RECENT_WINDOW_DAYS, MIN_SESSIONS_FOR_DRIFT, RECENT_WINDOW_DAYS),
    )

    for row in rows:
        already = await _alert_exists(row["format_guess"], "skill_decay")
        if already:
            continue

        await execute_insert(
            """
            INSERT INTO drift_alerts
                (format_name, alert_type, severity, metric_value, metric_detail)
            VALUES ($1, 'skill_decay', 'critical', $2, $3)
            """,
            (
                row["format_guess"],
                row["new_rate"],
                f'{{"old_rate": {row["old_rate"]:.2f}, "new_rate": {row["new_rate"]:.2f}, "recent_sessions": {row["recent_sessions"]}}}',
            ),
        )
        logger.info(
            "Drift alert: skill_decay for '%s' (was=%.2f, now=%.2f)",
            row["format_guess"],
            row["old_rate"],
            row["new_rate"],
        )


async def _alert_exists(format_name: str, alert_type: str) -> bool:
    """Check if an unresolved alert already exists for this format+type."""
    rows = await execute_query(
        """
        SELECT id FROM drift_alerts
        WHERE format_name = $1 AND alert_type = $2 AND resolved = FALSE
        LIMIT 1
        """,
        (format_name, alert_type),
    )
    return bool(rows)
