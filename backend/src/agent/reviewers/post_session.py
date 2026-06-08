"""
Post-session hook — fires both background reviewers as asyncio tasks.

Called from terminal graph nodes (export_node, review_ready_node, start_over_node).
Never blocks the main agent loop. Failures are logged but do not affect the session.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from src.agent.reviewers.drift_detector import run_drift_detection
from src.agent.reviewers.memory_reviewer import run_memory_reviewer
from src.agent.reviewers.skill_draft_applier import apply_approved_drafts
from src.agent.reviewers.skill_reviewer import run_skill_reviewer
from src.agent.reviewers.synthesis import run_synthesis_check

logger = logging.getLogger(__name__)


def build_session_summary(state: dict[str, Any], thread_id: str) -> dict[str, Any]:
    """Build a structured session summary from the agent state for reviewers."""
    plan = state.get("extraction_plan") or {}
    tables = plan.get("tables", [])

    format_guess = "unknown"
    if tables:
        format_guess = tables[0].get("format_name", "unknown")

    documents = state.get("documents", [])
    filenames = [
        d.get("filename", d.get("doc_id", "?"))
        for d in (documents if isinstance(documents, list) else [])
    ]

    return {
        "thread_id": thread_id,
        "user_id": state.get("user_id", ""),
        "format_guess": format_guess,
        "corrections_made": state.get("plan_correction_count", 0),
        "tool_call_count": state.get("plan_tool_call_count", 0),
        "outcome": state.get("phase", "unknown"),
        "table_count": len(tables),
        "source_files": filenames,
        "plan_summary": plan.get("summary_card", {}),
    }


def fire_background_reviewers(state: dict[str, Any], thread_id: str) -> None:
    """
    Launch both reviewers as fire-and-forget asyncio tasks.

    Called from terminal graph nodes. The main request returns immediately.
    Reviewer failures are caught and logged — they never surface to the user.
    """
    summary = build_session_summary(state, thread_id)

    logger.info(
        "Firing background reviewers for thread=%s format=%s corrections=%d",
        thread_id,
        summary["format_guess"],
        summary["corrections_made"],
    )

    loop = asyncio.get_event_loop()
    loop.create_task(_safe_run("skill_reviewer", run_skill_reviewer(summary)))
    loop.create_task(_safe_run("memory_reviewer", run_memory_reviewer(summary)))
    loop.create_task(_safe_run("drift_detector", run_drift_detection(summary)))
    loop.create_task(_safe_run("synthesis", run_synthesis_check(summary)))
    loop.create_task(_safe_run("skill_draft_applier", apply_approved_drafts(summary)))


async def _safe_run(name: str, coro) -> None:
    """Wrap a reviewer coroutine so exceptions are logged, never raised."""
    try:
        await coro
    except Exception:
        logger.exception("Background %s failed (non-fatal)", name)
