"""
Render tools — backend LangChain tools that push rich UI cards to the frontend
via copilotkit_emit_state. The LLM calls these during plan generation so the
chat panel shows a summary card and extraction plan before the HITL gate fires.

Tool names use camelCase to match the useRenderTool registration names on the
frontend (renderSummaryCard, renderExtractionPlan). The actual emit is handled
in plan.py's dispatch loop where RunnableConfig is available.
"""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool


@tool("renderSummaryCard")
def render_summary_card(
    doc_name: str,
    page_count: int,
    table_count: int,
    rate_types: list[str],
    confidence_score: float,
) -> str:
    """
    Render a summary card in the chat panel showing document metadata.
    Call this after reading the uploaded document, before producing the plan.
    Parameters match the SummaryCard schema on the frontend.
    doc_name: filename of the uploaded document
    page_count: number of pages
    table_count: number of rate tables detected
    rate_types: list of detected rate type strings
    confidence_score: detection confidence 0-100
    """
    return "renderSummaryCard:ok"


@tool("renderExtractionPlan")
def render_extraction_plan(
    tables: list[dict[str, Any]],
    total_tables: int,
    plan_description: str = "",
) -> str:
    """
    Render an extraction plan card in the chat panel showing per-table column mappings.
    Call this after assembling column assignments, before firing the HITL interrupt.
    tables: list of table objects with fields: table_id (str), rate_type (str),
            column_assignments (object mapping source column to field name),
            confidence (float 0-1), and optionally carrier_config (str) and needs_clarification (bool).
    total_tables: total number of tables in the plan.
    plan_description: plain-language markdown explanation of what will be extracted —
        which columns map to which fields, what user answers resolved, what defaults apply.
        Write this as a readable summary an actuary can scan in 10 seconds.
        Example: "I'll extract COI rates from Table 1 (p12, 180 rows).\n- Age: column AGE\n- Gender: column GENDER\n- Rate: column RATE_VALUE\n\nConfidence: High (94%)"
    """
    return "renderExtractionPlan:ok"
