"""
Agent domain tools — actions the LLM can take during plan generation.

ask_clarifying_questions  → signals HITL interrupt for actuary clarification
create_skill_draft        → queue a new skill for actuary review
patch_skill_draft         → queue a targeted edit to an existing skill for actuary review
search_past_experiences   → query episodic memory (Layer 2) for prior corrections
capture_experience        → record HITL outcome to skill_experiences table
list_drift_alerts         → query unresolved drift alerts (action parity with GET /drift-alerts)
resolve_drift_alert       → resolve a drift alert (action parity with POST /drift-alerts/{id}/resolve)
list_skill_drafts         → query pending skill drafts (action parity with GET /skill-drafts)
get_user_preferences      → read user preferred formats (action parity with GET /user-preferences/{id})
"""

from __future__ import annotations

import json
import logging
from typing import Any, Literal

from langchain_core.tools import tool

from src.db.connection import execute_insert, execute_query
from src.skills.skill_guard import validate_skill

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Tool 1: Clarifying questions
# ---------------------------------------------------------------------------


@tool
def ask_clarifying_questions(questions: list[dict]) -> str:
    """Batch clarifying questions for the actuary. Returns __CLARIFY__ signal for HITL interrupt.

    Each question must be a dict with:
      question_id (str): unique stable key, e.g. "rate_id", "schema_type", "gender"
      question (str): the question text shown to the actuary
      question_type (str): "confirmation" if LLM has a proposed value, "resolution" if unknown
      field (str): which CIR field this resolves: "rate_id", "rate_type", "schema_type",
                   "gender", "band", "uw_class", "duration", "effective_date", etc.
      proposed_value (str, optional): for confirmation questions only — the value LLM proposes
      required (bool): True for rate_id and rate_type — these are always mandatory
      context (str, optional): hint text shown below the question
      table_id (str, optional): which table this question relates to
      options (list[str], optional): if provided, render as pill buttons instead of text input.

    MANDATORY FIELDS — rate_id and rate_type MUST appear in every Round 1 call:
      - rate_id: always resolution (never inferred) — actuary owns this value
      - rate_type: always resolution — LifePRO segment code owned by actuary (PR, DB, CV, DI, CM)

    CONFIDENCE GATE — only call ask_clarifying_questions if confidence < 0.90 or
    any table still has needs_clarification=True. Do NOT ask questions if both gates pass.

    Example Round 1 (mandatory fields + schema detection):
      [{
        "question_id": "rate_id",
        "question": "What is the Rate ID for this extraction?",
        "question_type": "resolution",
        "field": "rate_id",
        "required": True
      }, {
        "question_id": "rate_type",
        "question": "What LifePRO rate type (segment code) applies?",
        "question_type": "resolution",
        "field": "rate_type",
        "required": True,
        "context": "e.g. PR, DB, CV, DI, CM"
      }, {
        "question_id": "schema_type",
        "question": "I detected the output schema as AGE_DURATION — does that look right?",
        "question_type": "confirmation",
        "field": "schema_type",
        "proposed_value": "age_duration",
        "options": ["age_duration", "attained_age", "declared_interest"],
        "required": False
      }]
    """
    return "__CLARIFY__:" + json.dumps(questions)


# ---------------------------------------------------------------------------
# Tools 2 & 3: skill draft primitives — Hermes-style self-improvement via Aurora
# ---------------------------------------------------------------------------


@tool
async def create_skill_draft(
    skill_name: str,
    full_content: str,
    trigger_patterns: list[str] = [],
    rationale: str = "",
) -> str:
    """
    Queue a brand-new skill for actuary review.
    Use only when no skill for this format exists yet.
    full_content: complete markdown for the new skill file.
    All changes go to skill_drafts table — actuary approves before going live.
    """
    valid, reason = validate_skill(full_content)
    if not valid:
        return f"Skill guard rejected: {reason}. Revise content and try again."

    await execute_insert(
        """
        INSERT INTO skill_drafts
            (skill_name, action, patch_old, patch_new, full_content,
             trigger_patterns, rationale, status)
        VALUES ($1, 'create', NULL, NULL, $2, $3, $4, 'pending')
        """,
        (skill_name, full_content, trigger_patterns or None, rationale),
    )
    return f"New skill '{skill_name}' queued for actuary review. Rationale: {rationale}"


@tool
async def patch_skill_draft(
    skill_name: str,
    old_string: str,
    new_string: str,
    rationale: str = "",
) -> str:
    """
    Queue a targeted edit to an existing skill for actuary review.
    Prefer this over create_skill_draft when the skill already exists.
    old_string: exact text to replace (must be unique in the skill file).
    new_string: replacement text.
    All changes go to skill_drafts table — actuary approves before going live.
    """
    valid, reason = validate_skill(new_string)
    if not valid:
        return f"Skill guard rejected: {reason}. Revise content and try again."

    await execute_insert(
        """
        INSERT INTO skill_drafts
            (skill_name, action, patch_old, patch_new, full_content,
             trigger_patterns, rationale, status)
        VALUES ($1, 'patch', $2, $3, NULL, NULL, $4, 'pending')
        """,
        (skill_name, old_string, new_string, rationale),
    )
    return f"Patch for skill '{skill_name}' queued for actuary review. Rationale: {rationale}"


# ---------------------------------------------------------------------------
# Tool 3: search_past_experiences — episodic memory retrieval (Layer 2)
# ---------------------------------------------------------------------------


@tool
async def search_past_experiences(format_name: str, limit: int = 5) -> str:
    """
    Search past sessions for corrections on this format.
    Use this BEFORE making column assignments — check what previous
    actuaries corrected to avoid repeating the same mistake.
    """
    rows = await execute_query(
        """
        SELECT corrections, outcome, created_at::text
        FROM skill_experiences
        WHERE format_guess = $1 AND outcome = 'corrected'
        ORDER BY created_at DESC
        LIMIT $2
        """,
        (format_name, limit),
    )

    if not rows:
        return f"No prior corrections found for '{format_name}'. Proceed with current skill."

    return json.dumps(rows, indent=2, default=str)


# ---------------------------------------------------------------------------
# capture_experience — called by plan.py after HITL, not an LLM tool
# ---------------------------------------------------------------------------


async def capture_experience(
    thread_id: str,
    format_guess: str,
    corrections: dict[str, Any],
    outcome: str,
    tool_call_count: int = 0,
    doc_fingerprint: str = "",
    user_id: str = "",
) -> None:
    """Record HITL outcome to skill_experiences for the learning loop."""
    await execute_insert(
        """
        INSERT INTO skill_experiences
            (thread_id, format_guess, doc_fingerprint, corrections, outcome, tool_call_count, user_id)
        VALUES ($1, $2, $3, $4, $5, $6, $7)
        """,
        (
            thread_id,
            format_guess,
            doc_fingerprint or None,
            json.dumps(corrections),
            outcome,
            tool_call_count,
            user_id or None,
        ),
    )
    logger.info(
        "Captured experience: thread=%s user=%s format=%s outcome=%s",
        thread_id, user_id, format_guess, outcome,
    )


async def upsert_user_preferences(user_id: str, format_name: str = "") -> None:
    """Update user_preferences table — increment session count, track preferred formats."""
    if not user_id:
        return
    await execute_insert(
        """
        INSERT INTO user_preferences (user_id, session_count, last_seen_at)
        VALUES ($1, 1, now())
        ON CONFLICT (user_id) DO UPDATE SET
            session_count = user_preferences.session_count + 1,
            last_seen_at = now()
        """,
        (user_id,),
    )
    if format_name and format_name != "unknown":
        await execute_insert(
            """
            UPDATE user_preferences
            SET preferred_formats = array_append(
                array_remove(preferred_formats, $1), $2
            )
            WHERE user_id = $3
            """,
            (format_name, format_name, user_id),
        )


# ---------------------------------------------------------------------------
# Action parity tools — mirror user-facing API endpoints as agent tools
# ---------------------------------------------------------------------------


@tool
async def list_drift_alerts(resolved: bool = False) -> str:
    """
    List drift alerts from the monitoring system.
    Use this to check if any formats are showing rising correction rates
    or skill decay before making extraction decisions.
    resolved=False returns only active (unresolved) alerts.
    """
    rows = await execute_query(
        """
        SELECT id::text, format_name, alert_type, severity, metric_value,
               metric_detail, resolved, created_at::text
        FROM drift_alerts
        WHERE resolved = $1
        ORDER BY created_at DESC
        LIMIT 20
        """,
        (resolved,),
    )
    if not rows:
        status = "resolved" if resolved else "unresolved"
        return f"No {status} drift alerts found."
    return json.dumps(rows, indent=2, default=str)


@tool
async def resolve_drift_alert(alert_id: str) -> str:
    """
    Mark a drift alert as resolved after addressing the underlying issue.
    Use this after proposing a skill patch that fixes the flagged format's drift.
    """
    await execute_insert(
        """
        UPDATE drift_alerts
        SET resolved = TRUE, resolved_at = now()
        WHERE id = $1::uuid AND resolved = FALSE
        """,
        (alert_id,),
    )
    return f"Drift alert {alert_id} marked as resolved."


@tool
async def list_skill_drafts(status: str = "pending", skill_name: str = "") -> str:
    """
    List skill drafts from the review queue.
    Use this to check if an improvement you want to propose already exists,
    or to see if your prior proposals were accepted or rejected.
    status: 'pending', 'approved', or 'rejected'
    skill_name: optional filter by skill name
    """
    if skill_name:
        rows = await execute_query(
            """
            SELECT id::text, skill_name, action, rationale, status,
                   reviewer_notes, created_at::text, reviewed_at::text
            FROM skill_drafts
            WHERE status = $1 AND skill_name = $2
            ORDER BY created_at DESC
            LIMIT 10
            """,
            (status, skill_name),
        )
    else:
        rows = await execute_query(
            """
            SELECT id::text, skill_name, action, rationale, status,
                   reviewer_notes, created_at::text, reviewed_at::text
            FROM skill_drafts
            WHERE status = $1
            ORDER BY created_at DESC
            LIMIT 10
            """,
            (status,),
        )
    if not rows:
        filter_msg = f" for skill '{skill_name}'" if skill_name else ""
        return f"No {status} skill drafts found{filter_msg}."
    return json.dumps(rows, indent=2, default=str)


@tool
async def approve_skill_draft(draft_id: str, reviewer_notes: str = "") -> str:
    """
    Mark a pending skill draft as approved for application.
    The draft will be applied to the skill references directory by the
    background post-session applier — not immediately.
    Only call this after verifying the draft improves extraction quality.
    Returns 'approved:<skill_name>' on success.
    """
    rows = await execute_query(
        "SELECT skill_name FROM skill_drafts WHERE id = $1::uuid AND status = 'pending'",
        (draft_id,),
    )
    if not rows:
        return f"Draft {draft_id} not found or already reviewed."

    skill_name = rows[0]["skill_name"]
    await execute_insert(
        """
        UPDATE skill_drafts
        SET status = 'approved', reviewer_notes = $1, reviewed_at = now()
        WHERE id = $2::uuid
        """,
        (reviewer_notes, draft_id),
    )
    logger.info("Agent approved skill draft %s (%s) — pending disk application", draft_id, skill_name)
    return f"approved:{skill_name}"


@tool
async def reject_skill_draft(draft_id: str, reviewer_notes: str = "") -> str:
    """
    Reject a pending skill draft without applying it.
    Use when the proposed change would reduce extraction quality or violates constraints.
    Returns 'rejected' on success.
    """
    await execute_insert(
        """
        UPDATE skill_drafts
        SET status = 'rejected', reviewer_notes = $1, reviewed_at = now()
        WHERE id = $2::uuid AND status = 'pending'
        """,
        (reviewer_notes, draft_id),
    )
    logger.info("Agent rejected skill draft %s", draft_id)
    return f"rejected:{draft_id}"


@tool
async def get_user_preferences(user_id: str) -> str:
    """
    Read a user's preferred formats and correction style.
    Use this at session start to personalize format detection and
    avoid formats this user has consistently corrected in the past.
    """
    if not user_id:
        return "No user_id provided."
    rows = await execute_query(
        """
        SELECT user_id, display_name, preferred_formats, correction_style,
               session_count, last_seen_at::text
        FROM user_preferences
        WHERE user_id = $1
        """,
        (user_id,),
    )
    if not rows:
        return f"No preferences found for user '{user_id}'. This may be their first session."
    return json.dumps(rows[0], indent=2, default=str)
