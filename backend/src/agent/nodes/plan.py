"""
Plan generation nodes — LLM-driven extraction plan creation with MCP document
reading tools and on-demand skill loading.

The LLM reads uploaded documents via MCP, identifies rate formats by loading
skills, and produces a structured ExtractionPlanData.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import time as _time
from typing import Any, Literal, Optional

from src.logging_config import node_log, step_log

import uuid as _uuid
from langchain_core.callbacks.manager import adispatch_custom_event
from copilotkit.langgraph import copilotkit_emit_message, copilotkit_emit_state
from src.agent.interrupt import copilotkit_interrupt
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.errors import GraphInterrupt
from langgraph.graph import END
from langgraph.types import Command
from pydantic import BaseModel, Field

from src.agent.reviewers.post_session import fire_background_reviewers
from src.agent.state import AgentState, HITLResponse
from src.config import config
from src.config import config as _app_config
from src.agent.tools.agent_tools import (
    ask_clarifying_questions,
    capture_experience,
    get_user_preferences,
    search_past_experiences,
    upsert_user_preferences,
)
from src.agent.tools.mcp_config import (
    MCP_SERVER_CONFIG,
    PLAN_MCP_TOOLS,
)
from src.agent.tools.mcp_utils import unwrap_mcp_result
from src.agent.tools.skill_tools import list_skills, load_context, load_skill
from src.agent.tools.render_tools import render_summary_card, render_extraction_plan
from src.agent.prompts import SYSTEM_PROMPT

logger = logging.getLogger(__name__)

_MAX_CORRECTIONS = _app_config.max_corrections
_MAX_LLM_ROUNDS = _app_config.max_llm_rounds


# ---------------------------------------------------------------------------
# Pydantic models for structured output
# ---------------------------------------------------------------------------


class RowAxis(BaseModel):
    field: str
    start: int = 0  # 0-based row index where data begins (after headers)


class ColGroup(BaseModel):
    start: int  # 0-based column index (inclusive)
    end: int    # 0-based column index (inclusive)
    field: str  # e.g. "age"
    age_start: Optional[int] = None  # issue age at the first column in this group
    constants: dict[str, Any] = Field(default_factory=dict)  # e.g. {"gender": "Male"}


class MatrixConfig(BaseModel):
    row_axis: RowAxis
    col_groups: list[ColGroup]
    cell_field: str = "rate"
    constants: dict[str, Any] = Field(default_factory=dict)  # plan-level constants (band, uw_class)
    header_rows_to_skip: int = 0


class TablePlanEntry(BaseModel):
    table_id: int
    doc_id: str
    rate_type: str = ""          # LifePRO segment code e.g. "PR", "DB", "CV"
    schema_type: str = "age_duration"  # CIR output shape: "age_duration" | "attained_age" | "declared_interest"
    format_name: str = ""
    sheet_name: Optional[str] = None  # Excel only: sheet the LLM read this table from
    column_assignments: dict[int, str] = Field(default_factory=dict)
    confidence: float = 0.0
    needs_clarification: bool = False
    extraction_mode: Optional[Literal["flat", "matrix_pivot"]] = "flat"
    matrix_config: Optional[MatrixConfig] = None


class JoinRule(BaseModel):
    source_doc_id: str
    source_table_id: int
    factor_doc_id: str
    factor_table_id: int
    join_key: str
    operation: Literal["multiply", "lookup"]
    factor_doc_type: Optional[str] = None
    factor_sheet_name: Optional[str] = None


class SummaryCard(BaseModel):
    source_files: list[str] = Field(default_factory=list)
    table_count: int = 0
    rate_types: list[str] = Field(default_factory=list)
    confidence_score: float = 0.0


class ExtractionPlanData(BaseModel):
    tables: list[TablePlanEntry] = Field(default_factory=list)
    join_rules: list[JoinRule] = Field(default_factory=list)
    unknowns: list[dict[str, Any]] = Field(default_factory=list)
    summary_card: SummaryCard = Field(default_factory=SummaryCard)
    pending_correction: Optional[str] = None


# ---------------------------------------------------------------------------
# Mandatory questions + dynamic loop helpers
# ---------------------------------------------------------------------------

_MANDATORY_FIELDS = [
    {
        "question_id": "rate_id",
        "question": "What is the Rate ID for this extraction?",
        "question_type": "resolution",
        "field": "rate_id",
        "required": True,
    },
    {
        "question_id": "rate_type",
        "question": "What LifePRO rate type (segment code) applies? e.g. PR, DB, CV, DI, CM",
        "question_type": "resolution",
        "field": "rate_type",
        "required": True,
    },
]


def _ensure_mandatory_questions(questions: list[dict]) -> list[dict]:
    """Guarantee rate_id and rate_type appear in questions list.

    Injects them at the front if the LLM omitted them. Does not duplicate
    if already present.
    """
    existing_fields = {q.get("field") for q in questions}
    injected = [m for m in _MANDATORY_FIELDS if m["field"] not in existing_fields]
    return injected + questions


def _needs_another_round(plan: dict) -> bool:
    """Return True if the clarification loop must continue.

    Stops only when ALL tables have needs_clarification=False AND confidence >= 0.90.
    """
    tables = plan.get("tables", [])
    if not tables:
        return False
    for table in tables:
        if table.get("needs_clarification", False):
            return True
        if table.get("confidence", 0.0) < 0.90:
            return True
    return False


def _normalise_questions(questions: list) -> list[dict]:
    """Normalise question objects into full ClarifyQuestion dicts.

    Accepts both string questions (legacy) and dict questions.
    Preserves all fields: question_type, field, proposed_value, required, options.
    """
    result = []
    for i, q in enumerate(questions):
        if isinstance(q, str):
            result.append({
                "question_id": str(i),
                "question": q,
                "question_type": "resolution",
                "field": "",
                "required": False,
                "context": "The agent needs this to complete the extraction plan.",
            })
        else:
            normalised: dict = {
                "question_id": q.get("question_id", str(i)),
                "question": q.get("question", ""),
                "question_type": q.get("question_type", "resolution"),
                "field": q.get("field", ""),
                "required": q.get("required", False),
                "context": q.get("context", "The agent needs this to complete the extraction plan."),
            }
            if "options" in q:
                normalised["options"] = q["options"]
            if "proposed_value" in q:
                normalised["proposed_value"] = q["proposed_value"]
            if "table_id" in q:
                normalised["table_id"] = q["table_id"]
            result.append(normalised)
    return result


# ---------------------------------------------------------------------------
# Node implementations
# ---------------------------------------------------------------------------



def _build_user_intent_context(intent: dict) -> str:
    """Build system prompt injection for pre_plan_user_intent answers.

    Includes explicit field-mapping instructions for all actuary-supplied
    metadata (rate category, rate ID, band, UW class, gender, sheet, DI fields)
    so the LLM sets the correct constants in column_assignments and table entries.
    """
    if not intent:
        return ""
    lines = [
        "## User Extraction Intent",
        "The actuary specified the following before planning began. "
        "Treat this as authoritative — do not contradict it.\n",
        f"- LifePRO rate category: {intent.get('rate_category', 'not specified')}",
        f"- Rate types to focus on: {intent.get('rate_types', 'not specified')}",
        f"- Table scope: {intent.get('table_scope', 'not specified')}  (group vs individual)",
        f"- Include flat extras / modifiers: {intent.get('include_modifiers', 'not specified')}",
        f"- Additional notes: {intent.get('notes', 'none')}",
    ]

    rate_id = intent.get("rate_id", "")
    if rate_id:
        lines.append(
            f"\n**Rate ID: \"{rate_id}\".**\n"
            "Set constants.rate_id = this value on every table entry. "
            "NEVER leave rate_id blank or invent a different value."
        )

    band = intent.get("band", "")
    if band and band.upper() != "N/A":
        lines.append(
            f"\n**Band: {band}.**\n"
            f"Set constants.band = \"{band}\" on every ColGroup in matrix_config "
            "and on every flat table entry."
        )

    uw_class = intent.get("uw_class", "")
    if uw_class and uw_class.upper() != "N/A":
        lines.append(
            f"\n**UW Class: {uw_class}.**\n"
            f"Set constants.uw_class = \"{uw_class}\" on every table entry."
        )

    gender = intent.get("gender_filter", "")
    if gender and gender != "Both":
        lines.append(
            f"\n**Gender filter: {gender} only.**\n"
            f"For every ColGroup in matrix_config, set constants.gender = \"{gender}\". "
            f"For flat tables, set table-level constants.gender = \"{gender}\". "
            "Do NOT extract rows for other genders."
        )

    sheet = intent.get("sheet_selection", "")
    if sheet:
        lines.append(
            f"\n**Sheet filter: only process sheet \"{sheet}\".**\n"
            f"Set sheet_name = \"{sheet}\" on every TablePlanEntry. "
            "Do not process other sheets."
        )

    # Declared Interest specific fields
    di_fields = {
        "di_investment_code": "Investment Code",
        "di_rate_duration_period_code": "Rate Duration Period Code",
        "di_duration": "Duration",
        "di_multiplier": "Multiplier",
    }
    di_lines = []
    for key, label in di_fields.items():
        val = intent.get(key, "")
        if val and val.upper() != "N/A":
            di_lines.append(f"  - {label}: {val}")
    if di_lines:
        lines.append(
            "\n**Declared Interest table constants (set on every DI table entry):**\n"
            + "\n".join(di_lines) + "\n"
            "Map these directly into constants on each DI TablePlanEntry."
        )

    return "\n".join(lines)


def _build_user_message_context(messages_list: list, pending_correction: Optional[str]) -> str:
    """Extract user's last human message and format as injection context.

    Skipped during correction cycles so the LLM focuses on the correction text,
    not the original upload message.
    """
    if pending_correction:
        return ""
    last_human = next(
        (m for m in reversed(messages_list) if isinstance(m, HumanMessage)), None
    )
    if not last_human or not last_human.content:
        return ""
    raw = last_human.content
    if isinstance(raw, list):
        raw = " ".join(
            b.get("text", "") if isinstance(b, dict) else str(b) for b in raw
        )
    text = str(raw).strip()
    if not text:
        return ""
    return (
        "\n\n## User's Original Instruction\n"
        "The user provided this instruction when uploading the file. "
        "Treat it as authoritative — honour sheet names, gender filters, "
        "rate type preferences, and any other specifics directly in the plan. "
        "For gender filters (e.g. 'Female rates only'), set the appropriate "
        "constants on each ColGroup or table entry.\n\n"
        f"> {text}"
    )


async def plan_generation_node(
    state: AgentState, config: RunnableConfig
) -> Command[Literal["plan_clarification_hitl_node", "plan_confirmation_hitl_node", "start_over_node"]]:
    """Build extraction plan by invoking the LLM with MCP + skill tools."""
    try:
        thread_id = config.get("configurable", {}).get("thread_id", "unknown")
        _plan_start = _time.perf_counter()
        logger.info(
            "plan_generation_node entered",
            extra={"thread_id": thread_id, "docs": len(state.get("documents", [])),
                   "plan_correction_count": state.get("plan_correction_count", 0)},
        )
        node_log(logger, "node.enter", "plan_generation_node", thread_id,
                 phase=state.get("phase", ""),
                 input_summary=[f"documents:{len(state.get('documents', []))}",
                                f"correction_count:{state.get('plan_correction_count', 0)}",
                                f"has_answers:{bool(state.get('pending_clarification_answers'))}"])
        # Build cumulative UI state — copilotkit_emit_state REPLACES the frontend's
        # accumulated state each call, so we must include all render keys.
        ui_state: dict[str, Any] = {
            "phase": "plan_generating",
            "llm_round": 0,
            "progress_message": "Reading documents and identifying rate formats…",
            "agent_steps": [],  # clear parse-turn steps immediately
        }
        await copilotkit_emit_state(config, ui_state)

        documents = state.get("documents", [])
        if not documents:
            node_log(logger, "node.exit", "plan_generation_node", thread_id, phase="error",
                     duration_ms=(_time.perf_counter() - _plan_start) * 1000,
                     output_summary=["goto:start_over_node", "no_documents"])
            return Command(
                goto="start_over_node",
                update={"phase": "error", "error": "No documents available for plan generation."},
            )

        # Inject clarification answers from the previous HITL round (if any)
        pending_answers = state.get("pending_clarification_answers")

        extraction_plan, clarification_questions, draft_plan, tool_call_count = await _run_plan_generation(
            documents, state, config, pending_answers=pending_answers, ui_state=ui_state
        )

        accumulated_steps = ui_state.get("agent_steps", []) if ui_state else []
        cumulative_tool_calls = state.get("plan_tool_call_count", 0) + tool_call_count

        if clarification_questions is not None:
            node_log(logger, "node.exit", "plan_generation_node", thread_id, phase="plan_generating",
                     duration_ms=(_time.perf_counter() - _plan_start) * 1000,
                     output_summary=["goto:plan_clarification_hitl_node",
                                     f"questions:{len(clarification_questions)}"])
            update: dict[str, Any] = {
                "pending_clarification_questions": clarification_questions,
                "pending_clarification_answers": None,
                "agent_steps": accumulated_steps,
                "plan_tool_call_count": cumulative_tool_calls,
            }
            if draft_plan:
                update["extraction_plan"] = draft_plan
            return Command(goto="plan_clarification_hitl_node", update=update)

        # Guard: if the LLM produced an empty plan (0 tables), don't silently end.
        # Route to start_over_node with a clear message so the session resets cleanly.
        tables = extraction_plan.get("tables", []) if isinstance(extraction_plan, dict) else []
        if not tables:
            node_log(logger, "node.exit", "plan_generation_node", thread_id, phase="plan_ready",
                     duration_ms=(_time.perf_counter() - _plan_start) * 1000,
                     output_summary=["goto:start_over_node", "empty_plan"])
            await copilotkit_emit_message(
                config,
                "I wasn't able to build an extraction plan. Let's start over.",
            )
            return Command(
                goto="start_over_node",
                update={
                    "phase": "plan_ready",
                    "extraction_plan": None,
                    "agent_steps": accumulated_steps,
                    "plan_tool_call_count": cumulative_tool_calls,
                },
            )

        update_dict: dict[str, Any] = {
            "phase": "plan_ready",
            "extraction_plan": extraction_plan,
            "pending_clarification_answers": None,
            "rejection_feedback": None,
            "agent_steps": accumulated_steps,
            "plan_tool_call_count": cumulative_tool_calls,
        }

        node_log(logger, "node.exit", "plan_generation_node", thread_id, phase="plan_ready",
                 duration_ms=(_time.perf_counter() - _plan_start) * 1000,
                 output_summary=["goto:plan_confirmation_hitl_node",
                                 f"tables:{len(tables)}"])
        return Command(
            goto="plan_confirmation_hitl_node",
            update=update_dict,
        )

    except GraphInterrupt:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.exception("plan_generation_node failed")
        node_log(logger, "node.error", "plan_generation_node", thread_id, error=str(exc))
        return Command(
            goto="start_over_node",
            update={"phase": "error", "error": str(exc)},
        )


async def plan_confirmation_hitl_node(
    state: AgentState, config: RunnableConfig
) -> Command[Literal["plan_generation_node", "start_over_node", "extraction_node"]]:
    """HITL gate: block until the actuary confirms or corrects the plan."""
    try:
        correction_count = state.get("plan_correction_count", 0)
        thread_id = config.get("configurable", {}).get("thread_id", "unknown")
        _start = _time.perf_counter()
        logger.info("plan_confirmation_hitl_node entered", extra={"thread_id": thread_id, "plan_correction_count": correction_count})
        node_log(logger, "node.enter", "plan_confirmation_hitl_node", thread_id,
                 phase=state.get("phase", ""),
                 input_summary=[f"correction_count:{correction_count}",
                                "has_plan" if state.get("extraction_plan") else "no_plan"])

        if correction_count >= _MAX_CORRECTIONS:
            await copilotkit_emit_state(config, {"phase": "idle"})
            return Command(
                goto="start_over_node",
                update={
                    "phase": "idle",
                    "error": (
                        "Maximum correction cycles reached. "
                        "Please start a new session."
                    ),
                },
            )

        pre_interrupt_ui: dict[str, Any] = {"phase": "plan_ready"}
        if state.get("agent_steps"):
            pre_interrupt_ui["agent_steps"] = state["agent_steps"]
        await copilotkit_emit_state(config, pre_interrupt_ui)

        step_log(logger, "plan_confirmation_hitl_node", thread_id, "hitl", "plan_confirmation_interrupt")
        answer, _msgs = copilotkit_interrupt(
            action="confirmExtractionPlan",
            args={"plan": state.get("extraction_plan")},
        )

        # answer is a JSON string from the frontend resolve() call
        try:
            parsed = json.loads(answer) if isinstance(answer, str) else answer
        except (json.JSONDecodeError, TypeError):
            parsed = answer
        hitl = HITLResponse.parse(parsed)

        # --- Self-evolving: capture experience on every HITL outcome ---
        plan = state.get("extraction_plan") or {}
        tables = plan.get("tables", [])
        format_guess = tables[0].get("format_name", "unknown") if tables else "unknown"
        thread_id = config.get("configurable", {}).get("thread_id", "unknown")
        user_id = state.get("user_id", "")

        if hitl.action != "confirmed":
            correction_text = hitl.text or str(answer)
            await capture_experience(
                thread_id=thread_id,
                format_guess=format_guess,
                corrections={"correction": correction_text},
                outcome="corrected",
                tool_call_count=correction_count + 1,
                user_id=user_id,
            )
            await copilotkit_emit_message(
                config,
                f"Got it — revising the plan. Correction: *{correction_text}*",
            )
            node_log(logger, "node.exit", "plan_confirmation_hitl_node", thread_id, phase="plan_generating",
                     duration_ms=(_time.perf_counter() - _start) * 1000,
                     output_summary=["goto:plan_generation_node", "correction"])
            return Command(
                goto="plan_generation_node",
                update={
                    "plan_correction_count": correction_count + 1,
                    "extraction_plan": {
                        **plan,
                        "pending_correction": correction_text,
                    },
                },
            )

        await capture_experience(
            thread_id=thread_id,
            format_guess=format_guess,
            corrections={},
            outcome="accepted",
            tool_call_count=0,
            user_id=user_id,
        )
        await upsert_user_preferences(user_id, format_guess)
        await copilotkit_emit_message(config, "Plan confirmed — starting extraction now…")
        node_log(logger, "node.exit", "plan_confirmation_hitl_node", thread_id, phase="extracting",
                 duration_ms=(_time.perf_counter() - _start) * 1000,
                 output_summary=["goto:extraction_node", "confirmed"])
        return Command(goto="extraction_node", update={})

    except GraphInterrupt:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.exception("plan_confirmation_hitl_node failed")
        node_log(logger, "node.error", "plan_confirmation_hitl_node", thread_id, error=str(exc))
        return Command(
            goto="start_over_node",
            update={"phase": "error", "error": str(exc)},
        )


async def plan_clarification_hitl_node(
    state: AgentState, config: RunnableConfig
) -> Command[Literal["plan_generation_node"]]:
    """HITL gate: pause for user clarification answers, then resume plan generation."""
    try:
        questions = state.get("pending_clarification_questions") or []
        thread_id = config.get("configurable", {}).get("thread_id", "unknown")
        _start = _time.perf_counter()
        logger.info("plan_clarification_hitl_node entered", extra={"thread_id": thread_id, "questions": len(questions)})
        node_log(logger, "node.enter", "plan_clarification_hitl_node", thread_id,
                 phase=state.get("phase", ""),
                 input_summary=[f"questions:{len(questions)}"])
        await copilotkit_emit_state(config, {"phase": "plan_ready"})

        # Frontend ClarifyingQuestionsSchema expects [{question_id, question, context?}] objects.
        # The LLM's ask_clarifying_questions tool returns mixed formats; normalise here,
        # ensure mandatory fields, and preserve new fields (question_type, field, proposed_value, etc.).
        normalised_questions = _normalise_questions(questions)
        normalised_questions = _ensure_mandatory_questions(normalised_questions)
        step_log(logger, "plan_clarification_hitl_node", thread_id, "hitl", "clarification_interrupt")
        # copilotkit_interrupt wraps the LangGraph interrupt and does response[-1].content.
        # With ag_ui_langgraph the resume value is a raw dict (not a message list), which
        # causes a KeyError inside copilotkit_interrupt. We intercept and call the raw
        # LangGraph interrupt directly so we always get the resume value.
        from langgraph.types import interrupt as _lg_interrupt
        _resume_value: Any = _lg_interrupt({
            "__copilotkit_interrupt_value__": {"action": "clarifyQuestions", "args": {"questions": normalised_questions}},
            "__copilotkit_messages__": [],
        })

        # _resume_value is either:
        # - A list of LangChain messages (CopilotKit frontend) → last one's content
        # - A raw dict {"answers": {...}} (ag_ui_langgraph / our curl)
        # - A nested dict {"action": ..., "args": {"answers": {...}}} (our curl E2E format)
        if isinstance(_resume_value, list) and _resume_value:
            raw: Any = _resume_value[-1].content if hasattr(_resume_value[-1], "content") else _resume_value[-1]
        else:
            raw = _resume_value

        try:
            clarify_answer = json.loads(raw) if isinstance(raw, str) else raw
        except (json.JSONDecodeError, TypeError):
            clarify_answer = raw

        # Handle nested {"action":..., "args": {"answers": {...}}} (our curl format)
        if isinstance(clarify_answer, dict) and "args" in clarify_answer:
            clarify_answer = clarify_answer.get("args", clarify_answer)
        answers_dict: dict[str, str] = clarify_answer.get("answers", clarify_answer) if isinstance(clarify_answer, dict) else {}
        # Drop empty-string answers — they are un-answered fields, not meaningful empty values
        answers_dict = {k: v for k, v in answers_dict.items() if v}

        # Emit a persistent summary so the user sees what they answered
        if answers_dict:
            parts = []
            for q in normalised_questions:
                qid = q.get("question_id", "") if isinstance(q, dict) else ""
                qlabel = q.get("question", q) if isinstance(q, dict) else q
                answer_val = answers_dict.get(qid, "—")
                if answer_val != "—":
                    parts.append(f"**{qlabel}:** {answer_val}")
            summary = "Answers received — " + " · ".join(parts) + ". Updating plan…" if parts else "Answers received — updating plan…"
        else:
            summary = "Answers received — updating plan…"
        await copilotkit_emit_message(config, summary)

        node_log(logger, "node.exit", "plan_clarification_hitl_node", thread_id,
                 phase=state.get("phase", ""),
                 duration_ms=(_time.perf_counter() - _start) * 1000,
                 output_summary=["goto:plan_generation_node", f"answers:{len(answers_dict)}"])
        return Command(
            goto="plan_generation_node",
            update={
                "pending_clarification_answers": answers_dict,
                "pending_clarification_questions": None,
            },
        )

    except GraphInterrupt:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.exception("plan_clarification_hitl_node failed")
        node_log(logger, "node.error", "plan_clarification_hitl_node", thread_id, error=str(exc))
        return Command(
            goto="plan_generation_node",
            update={
                "pending_clarification_answers": None,
                "pending_clarification_questions": None,
            },
        )


async def start_over_node(
    state: AgentState, config: RunnableConfig
) -> dict[str, Any]:
    """Terminal node reached when the correction loop cap is exceeded."""
    thread_id = config.get("configurable", {}).get("thread_id", "unknown")
    _start = _time.perf_counter()
    node_log(logger, "node.enter", "start_over_node", thread_id,
             phase=state.get("phase", ""),
             input_summary=[f"corrections:{state.get('plan_correction_count', 0)}",
                            f"error:{state.get('error', '')[:60]}"])
    await copilotkit_emit_state(config, {"phase": "idle"})

    fire_background_reviewers(state, thread_id)
    node_log(logger, "node.exit", "start_over_node", thread_id,
             duration_ms=(_time.perf_counter() - _start) * 1000,
             output_summary=["goto:END", "session_reset"])

    return {
        "phase": "idle",
        "extraction_plan": None,
        "documents": [],
        "s3_keys": [],
        "cir_document": None,
        "sidecar": None,
        "validation_result": None,
        "plan_correction_count": 0,
        "pending_clarification_questions": None,
        "pending_clarification_answers": None,
        "pre_plan_user_intent": None,
        "error": state.get("error") or "Session reset. Please upload a new document.",
    }


# ---------------------------------------------------------------------------
# LLM + tool dispatch loop
# ---------------------------------------------------------------------------


def _build_draft_plan_from_render(
    render_tables: Optional[list], documents: list
) -> dict[str, Any]:
    """Reconstruct a draft ExtractionPlanData from renderExtractionPlan args.

    The LLM renders the plan to the UI before asking clarification, so the
    render args contain all structural fields (matrix_config, sheet_name, etc.).
    We use this to populate state so the fast-path patch can skip the second
    full LLM cycle.
    """
    if not render_tables or not documents:
        return {}
    doc_id = documents[0].get("doc_id", "") if documents else ""
    tables = []
    for t in render_tables:
        try:
            entry = TablePlanEntry(
                table_id=int(t.get("table_id", 0)),
                doc_id=t.get("doc_id", doc_id),
                rate_type=t.get("rate_type", ""),
                format_name=t.get("format_name", ""),
                sheet_name=t.get("sheet_name"),
                extraction_mode=t.get("extraction_mode", "flat"),
                matrix_config=MatrixConfig.model_validate(t["matrix_config"]) if t.get("matrix_config") else None,
                confidence=float(t.get("confidence", 0.9)),
            )
            tables.append(entry.model_dump())
        except Exception:
            pass
    if not tables:
        return {}
    avg_confidence = sum(t.get("confidence", 0.9) for t in render_tables) / len(render_tables)
    return ExtractionPlanData(
        tables=tables,
        summary_card=SummaryCard(
            source_files=[d.get("filename", "?") for d in documents],
            table_count=len(tables),
            confidence_score=avg_confidence,
        ),
    ).model_dump()


async def _run_plan_generation(
    documents: list,
    state: AgentState,
    runnable_config: RunnableConfig,
    pending_answers: Optional[dict[str, str]] = None,
    ui_state: Optional[dict[str, Any]] = None,
) -> tuple[dict[str, Any], Optional[list[dict]], dict[str, Any], int]:
    """Invoke the LLM in a tool-dispatch loop until structured output is produced.

    Returns a 4-tuple: (extraction_plan_dict, clarification_questions_or_None, draft_plan, tool_call_count).
    When the second element is not None, the caller should route to the
    clarification HITL node rather than storing the plan.
    draft_plan is the structural plan inferred from renderExtractionPlan args during
    this pass — used by the fast-path patch to skip the second full LLM cycle.
    tool_call_count is the total number of tool calls made across all rounds.
    """
    from langchain_aws import ChatBedrockConverse

    def _doc_tool_hint(d: dict) -> str:
        dtype = d.get("type", "?")
        doc_id = d.get("doc_id", "?")
        s3_key = d.get("s3_key", "")
        session_id = d.get("session_id", "")
        if dtype == "pdf":
            return (
                f"  doc_id={doc_id!r}, session_id={session_id!r} — "
                f"IMPORTANT: Do NOT call parse_pdf again. The document is already parsed. "
                f"Start with list_tables(doc_id={doc_id!r}, session_id={session_id!r})."
            )
        # excel
        return (
            f"  doc_id={doc_id!r}, s3_key={s3_key!r} — "
            f"use get_workbook_metadata(s3_key={s3_key!r}) then read_data_from_excel(s3_key={s3_key!r}, sheet_name=...)"
        )

    docs_context = "\n".join(
        f"- {d.get('filename', d.get('doc_id', '?'))} (type={d.get('type', '?')})\n{_doc_tool_hint(d)}"
        for d in (documents if isinstance(documents, list) else [])
    )

    client = MultiServerMCPClient(MCP_SERVER_CONFIG)
    try:
        mcp_tools = await asyncio.wait_for(client.get_tools(), timeout=15)
    except asyncio.TimeoutError:
        logger.warning("client.get_tools() timed out after 15s")
        await copilotkit_emit_message(
            runnable_config,
            "Document reading tools timed out — the inline MCP server did not respond. "
            "This is unexpected; check backend logs and retry.",
        )
        return _fallback_plan(documents), None, {}, 0
    except Exception as exc:
        logger.warning("MCP server error: %s", exc)
        await copilotkit_emit_message(
            runnable_config,
            "Document reading tools are unavailable — the inline MCP server failed to load. "
            "Check backend logs and retry.",
        )
        return _fallback_plan(documents), None, {}, 0
    filtered_mcp = [t for t in mcp_tools if t.name in PLAN_MCP_TOOLS]
    if not filtered_mcp:
        logger.warning("No MCP tools matched PLAN_MCP_TOOLS allowlist — MCP may be misconfigured")
        await copilotkit_emit_message(
            runnable_config,
            "Document reading tools are unavailable — no matching tools were found on the MCP server. "
            "Check the MCP server configuration.",
        )
        return _fallback_plan(documents), None, {}, 0
    # Only tools that serve planning: skill discovery, clarification, MCP reading,
    # and output. Admin/self-evolving tools (create_skill_draft, patch_skill_draft,
    # approve/reject_skill_draft, list_drift_alerts, resolve_drift_alert,
    # list_skill_drafts) are excluded — they consume rounds without aiding plan
    # generation and were causing the LLM to exhaust max_llm_rounds before
    # calling render_extraction_plan.
    agent_tools = [
        list_skills,
        load_skill,
        ask_clarifying_questions,
        search_past_experiences,
        get_user_preferences,
        render_summary_card,
        render_extraction_plan,
    ]
    all_tools = filtered_mcp + agent_tools

    skills_list = await list_skills.ainvoke({})
    skills_context = "\n".join(
        f"- {s['name']}: {s['trigger_patterns']}" for s in skills_list
    )
    tool_names = ", ".join(t.name for t in all_tools)
    agent_context = load_context()

    user_id = state.get("user_id", "")
    user_context = f"Current user_id: {user_id}" if user_id else "No user_id in session."

    # Extract pending_correction BEFORE building user message context (fixes variable ordering bug)
    correction_count = state.get("plan_correction_count", 0)
    pending_correction = (state.get("extraction_plan") or {}).get("pending_correction")

    intent = state.get("pre_plan_user_intent") or {}
    user_intent_context = _build_user_intent_context(intent)

    messages_list = list(state.get("messages", []))
    user_message_context = _build_user_message_context(messages_list, pending_correction)

    system_prompt = SYSTEM_PROMPT.format(
        agent_context=agent_context,
        user_context=user_context,
        documents_context=docs_context,
        skills_context=skills_context,
        tool_names=tool_names,
        user_intent_context=user_intent_context,
        max_rounds_minus_2=max(_MAX_LLM_ROUNDS - 2, 8),
    )
    if user_message_context:
        system_prompt += user_message_context

    from src.config import config as app_config
    from src.agent.nodes.chat import _resolve_model_id, _is_sonnet
    model_id = _resolve_model_id(state.get("model_id"), state)
    thinking_enabled = _is_sonnet(model_id)
    llm_kwargs: dict = {"model_id": model_id, "region_name": app_config.aws_default_region}
    if thinking_enabled:
        llm_kwargs["additional_model_request_fields"] = {
            "thinking": {"type": "enabled", "budget_tokens": app_config.plan_thinking_budget}
        }
    llm = ChatBedrockConverse(**llm_kwargs)
    llm_with_tools = llm.bind_tools(all_tools)
    user_msg = "Analyze the uploaded documents and produce an extraction plan."
    if pending_correction:
        user_msg = (
            f"Correction cycle {correction_count} of {_MAX_CORRECTIONS}. "
            f"The actuary provided this correction: {pending_correction}\n\n"
            "Please revise the extraction plan accordingly."
        )

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_msg),
    ]

    # Inject answers from the previous clarification HITL round
    if pending_answers is not None:
        if pending_answers:
            answers_text = json.dumps(pending_answers, indent=2)
            clarification_context = (
                f"Clarification answers from the actuary:\n{answers_text}\n\n"
                "Please continue plan generation using this context."
            )
        else:
            clarification_context = (
                "No clarification was provided. Please proceed with your best guess."
            )
        messages.append(HumanMessage(content=clarification_context))

    tools_by_name = {t.name: t for t in all_tools}

    _LLM_TIMEOUT = 45  # seconds per Bedrock call

    # Fire the force-output prompt 2 rounds before the limit so the LLM has
    # time to read all sheets before being asked to commit to JSON.
    # For a 9-sheet workbook: 1 metadata + 9 reads + 2 skill loads = 12 rounds
    # needed, so a fixed 4 fired too early. max_llm_rounds - 2 gives enough
    # headroom for any workbook that fits within the budget.
    _FORCE_OUTPUT_ROUND = max(_MAX_LLM_ROUNDS - 2, 8)

    _consecutive_timeouts = 0
    _last_render_tables: Optional[list] = None  # captured from renderExtractionPlan for fast-path draft
    _tool_call_count = 0  # total tool calls across all rounds — passed to session summary

    # Cumulative UI state — each emit_state replaces the frontend accumulator entirely
    _ui = ui_state if ui_state else {}

    # Accumulated steps for the AgentStepsPanel — grows across all rounds
    _steps: list[dict] = []

    for _round in range(_MAX_LLM_ROUNDS):
        _ui.update({
            "phase": "plan_generating",
            "llm_round": _round + 1,
            "progress_message": f"Analysing documents — round {_round + 1} of {_MAX_LLM_ROUNDS}…",
        })
        await copilotkit_emit_state(runnable_config, _ui)

        # Force the LLM to produce final JSON if it has been looping too long
        if _round == _FORCE_OUTPUT_ROUND:
            messages.append(HumanMessage(
                content=(
                    "IMPORTANT: You have used enough tool rounds. "
                    "You MUST now output the final ExtractionPlanData JSON — "
                    "no more tool calls. Use only the data you have already read. "
                    "Output the JSON block immediately."
                )
            ))

        # Emit reasoning step before each LLM call (Sonnet only)
        _reasoning_step: dict | None = None
        if thinking_enabled:
            _reasoning_step = {
                "type": "reasoning",
                "label": "Reasoning",
                "status": "running",
                "reasoning": "",
            }
            _steps.append(_reasoning_step)
            _ui["agent_steps"] = list(_steps)
            await copilotkit_emit_state(runnable_config, _ui)

        try:
            # emit-messages:False suppresses raw LLM text/JSON from streaming
            # into the chat panel while the plan is being generated.
            _llm_config = {"metadata": {"emit-messages": False, "emit-tool-calls": False}}
            _llm_start = _time.perf_counter()
            response: AIMessage = await asyncio.wait_for(
                llm_with_tools.ainvoke(messages, config=_llm_config),
                timeout=_LLM_TIMEOUT,
            )
            _thread_id = runnable_config.get("configurable", {}).get("thread_id", "unknown")
            _llm_duration_s = round(_time.perf_counter() - _llm_start, 1)
            step_log(logger, "plan_generation_node", _thread_id, "llm",
                     f"bedrock_round_{_round + 1}",
                     duration_ms=_llm_duration_s * 1000)

            # Extract and finalise the reasoning step
            if thinking_enabled and _reasoning_step is not None:
                thinking_text = ""
                if isinstance(response.content, list):
                    for block in response.content:
                        if isinstance(block, dict) and block.get("type") == "thinking":
                            thinking_text = block.get("thinking", "")
                            break
                _reasoning_step.update({
                    "status": "done",
                    "reasoning": thinking_text,
                    "duration_s": _llm_duration_s,
                })
                _ui["agent_steps"] = list(_steps)
                await copilotkit_emit_state(runnable_config, _ui)

        except asyncio.TimeoutError:
            _consecutive_timeouts += 1
            logger.warning(
                "LLM call timed out on round %d (consecutive timeouts: %d)",
                _round + 1, _consecutive_timeouts,
            )
            if _consecutive_timeouts >= 2:
                # Two consecutive timeouts — abort the loop; outer node will emit a chat message
                break
            # Single timeout — update the progress indicator silently, don't pollute chat
            _ui.update({"progress_message": f"Round {_round + 1} timed out — retrying…"})
            await copilotkit_emit_state(runnable_config, _ui)
            continue
        _consecutive_timeouts = 0
        messages.append(response)

        if not response.tool_calls:
            candidate_plan = _extract_plan_from_response(response, documents)
            if _needs_another_round(candidate_plan):
                messages.append(HumanMessage(
                    content=(
                        "The plan confidence is below 0.90 or some tables still need clarification. "
                        "Use ask_clarifying_questions to gather any remaining information. "
                        "Do NOT output the final plan yet."
                    )
                ))
                continue
            return candidate_plan, None, {}, _tool_call_count

        for tc in response.tool_calls:
            tool_name = tc["name"]
            tool_args = tc["args"]
            _tool_call_count += 1

            if tool_name == "ask_clarifying_questions":
                # After force-output round, suppress clarification and keep looping
                if _round >= _FORCE_OUTPUT_ROUND:
                    messages.append(ToolMessage(
                        content="Clarification suppressed — produce final JSON output now.",
                        tool_call_id=tc["id"],
                    ))
                    continue
                step_log(logger, "plan_generation_node", _thread_id, "tool",
                         "ask_clarifying_questions")
                result = ask_clarifying_questions.invoke(tool_args)
                if isinstance(result, str) and result.startswith("__CLARIFY__:"):
                    questions = json.loads(result.split(":", 1)[1])
                    draft = _build_draft_plan_from_render(_last_render_tables, documents)
                    return {}, questions, draft, _tool_call_count

            # Render tools: emit state so frontend reads cards from state snapshot.
            if tool_name == "renderSummaryCard":
                try:
                    await copilotkit_emit_state(runnable_config, _ui)
                    messages.append(ToolMessage(content="renderSummaryCard:ok", tool_call_id=tc["id"]))
                except Exception as e:
                    messages.append(ToolMessage(content=f"Error: {e}", tool_call_id=tc["id"]))
                continue

            if tool_name == "renderExtractionPlan":
                try:
                    _last_render_tables = tool_args.get("tables")
                    await adispatch_custom_event(
                        "manually_emit_tool_call",
                        {"name": "renderExtractionPlan", "args": tool_args, "id": str(_uuid.uuid4())},
                        config=runnable_config,
                    )
                    messages.append(ToolMessage(content="renderExtractionPlan:ok", tool_call_id=tc["id"]))
                except Exception as e:
                    messages.append(ToolMessage(content=f"Error: {e}", tool_call_id=tc["id"]))
                continue

            tool_fn = tools_by_name.get(tool_name)
            if tool_fn:
                # Emit a running step so the user can see which tool is active
                _step = {
                    "label": _step_label(tool_name),
                    "detail": _step_detail(tool_name, tool_args),
                    "status": "running",
                }
                _steps.append(_step)
                _ui["agent_steps"] = list(_steps)
                await copilotkit_emit_state(runnable_config, _ui)

                _tool_start = _time.perf_counter()
                try:
                    raw_result = await asyncio.wait_for(
                        tool_fn.ainvoke(tool_args), timeout=20
                    )
                    unwrapped = unwrap_mcp_result(raw_result)
                    content_str = json.dumps(unwrapped) if isinstance(unwrapped, (dict, list)) else str(unwrapped)
                    step_log(logger, "plan_generation_node", _thread_id, "mcp", tool_name,
                             duration_ms=(_time.perf_counter() - _tool_start) * 1000)
                    messages.append(
                        ToolMessage(content=content_str, tool_call_id=tc["id"])
                    )
                    _step["status"] = "done"
                except asyncio.TimeoutError:
                    logger.warning("Tool %s timed out after 20s", tool_name)
                    messages.append(
                        ToolMessage(content=f"Error: tool {tool_name} timed out", tool_call_id=tc["id"])
                    )
                    _step["status"] = "error"
                except Exception as e:
                    messages.append(
                        ToolMessage(content=f"Error: {e}", tool_call_id=tc["id"])
                    )
                    _step["status"] = "error"

                _ui["agent_steps"] = list(_steps)
                await copilotkit_emit_state(runnable_config, _ui)
            else:
                messages.append(
                    ToolMessage(content=f"Unknown tool: {tool_name}", tool_call_id=tc["id"])
                )

    # Prefer the last rendered plan over the zero-data fallback when the LLM
    # called renderExtractionPlan but never emitted final JSON.
    if _last_render_tables:
        draft = _build_draft_plan_from_render(_last_render_tables, documents)
        if draft:
            return draft, None, {}, _tool_call_count
    return _fallback_plan(documents), None, {}, _tool_call_count


def _extract_plan_from_response(response: AIMessage, documents: list) -> dict[str, Any]:
    """Extract ExtractionPlanData from the LLM's final text response."""
    raw = response.content
    if isinstance(raw, list):
        # Bedrock returns a list of content blocks — extract text blocks
        content = " ".join(
            b.get("text", "") if isinstance(b, dict) else str(b)
            for b in raw
        )
    elif isinstance(raw, str):
        content = raw
    else:
        content = str(raw)

    json_match = re.search(r"```json\s*(.*?)\s*```", content, re.DOTALL)
    raw_json = json_match.group(1) if json_match else content

    def _enrich_summary(plan: ExtractionPlanData) -> ExtractionPlanData:
        """Ensure summary_card reflects actual parsed tables when LLM omits it."""
        if plan.summary_card.table_count == 0 and plan.tables:
            avg_conf = sum(t.confidence for t in plan.tables) / len(plan.tables)
            plan.summary_card = SummaryCard(
                source_files=[d.get("filename", "?") for d in documents],
                table_count=len(plan.tables),
                confidence_score=avg_conf,
            )
        return plan

    try:
        parsed = safe_json_parse(raw_json)
        plan = _enrich_summary(ExtractionPlanData.model_validate(parsed))
        return plan.model_dump()
    except Exception:
        logger.warning("Could not parse structured plan from LLM response, attempting lenient parse")
        try:
            brace_match = re.search(r"\{.*\}", content, re.DOTALL)
            if brace_match:
                parsed = safe_json_parse(brace_match.group(0))
                plan = _enrich_summary(ExtractionPlanData.model_validate(parsed))
                return plan.model_dump()
        except Exception:
            pass

    return _fallback_plan(documents)


def _step_label(tool_name: str) -> str:
    """Human-readable label for an MCP tool call step."""
    return {
        "list_tables": "Listing tables",
        "get_table_rows": "Reading table rows",
        "get_table_headers": "Reading table headers",
        "read_data_from_excel": "Reading Excel data",
        "list_skills": "Checking available skills",
        "load_skill": "Loading skill",
        "create_skill_draft": "Creating skill draft",
        "renderExtractionPlan": "Rendering extraction plan",
        "renderSummaryCard": "Updating summary card",
        "ask_clarifying_questions": "Preparing clarifying questions",
    }.get(tool_name, tool_name)


def _step_detail(tool_name: str, args: dict) -> str | None:
    """Short detail string (table/sheet name) to show alongside the step label."""
    if tool_name in ("get_table_rows", "get_table_headers"):
        return args.get("table_id") or args.get("table_name")
    if tool_name == "read_data_from_excel":
        return args.get("sheet_name")
    if tool_name == "list_tables":
        return args.get("doc_id")
    return None


def _fallback_plan(documents: list) -> dict[str, Any]:
    """Minimal plan when LLM doesn't produce valid structured output."""
    return ExtractionPlanData(
        summary_card=SummaryCard(
            source_files=[d.get("filename", "?") for d in documents],
            table_count=0,
            confidence_score=0.0,
        ),
        unknowns=[{"question": "LLM could not produce a structured plan. Please review manually."}],
    ).model_dump()


def safe_json_parse(raw: str) -> Any:
    """Parse JSON with trailing-comma recovery (LAI-866 pattern)."""
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        cleaned = re.sub(r",\s*([}\]])", r"\1", raw)
        return json.loads(cleaned)


async def plan_reuse_hitl_node(
    state: AgentState, config: RunnableConfig
) -> Command[Literal["extraction_node", "chat_node"]]:
    """HITL gate: confirm plan reuse with optional rate_id/rate_type override."""
    try:
        import copy
        target_sheet = state.get("reuse_target_sheet", "")
        extraction_plan = state.get("extraction_plan") or {}
        tables = extraction_plan.get("tables", [])
        thread_id = config.get("configurable", {}).get("thread_id", "unknown")
        _start = _time.perf_counter()
        node_log(logger, "node.enter", "plan_reuse_hitl_node", thread_id,
                 phase=state.get("phase", ""),
                 input_summary=[f"target:{target_sheet}", f"tables:{len(tables)}"])

        first_table = tables[0] if tables else {}
        mc = first_table.get("matrix_config") or {}
        constants = mc.get("constants", {})
        current_rate_id = constants.get("rate_id", "")
        current_rate_type = first_table.get("rate_type", "")

        await copilotkit_emit_state(config, {"phase": "plan_ready"})

        step_log(logger, "plan_reuse_hitl_node", thread_id, "hitl", "reuse_interrupt")
        answer, _msgs = copilotkit_interrupt(
            action="applyPlanToSheet",
            args={
                "target_sheet": target_sheet,
                "current_rate_id": current_rate_id,
                "current_rate_type": current_rate_type,
            },
        )

        try:
            parsed = json.loads(answer) if isinstance(answer, str) else answer
        except (json.JSONDecodeError, TypeError):
            parsed = answer

        if not isinstance(parsed, dict) or parsed.get("action") == "cancelled":
            node_log(logger, "node.exit", "plan_reuse_hitl_node", thread_id,
                     duration_ms=(_time.perf_counter() - _start) * 1000,
                     output_summary=["goto:chat_node", "cancelled"])
            return Command(goto="chat_node", update={"reuse_target_sheet": None})

        new_rate_id = parsed.get("rate_id") or current_rate_id
        new_rate_type = parsed.get("rate_type") or current_rate_type

        new_plan = copy.deepcopy(extraction_plan)
        for table in new_plan.get("tables", []):
            table["sheet_name"] = target_sheet
            table["rate_type"] = new_rate_type
            t_mc = table.setdefault("matrix_config", {})
            t_constants = t_mc.setdefault("constants", {})
            t_constants["rate_id"] = new_rate_id
        new_plan.pop("pending_correction", None)

        await copilotkit_emit_message(
            config,
            f"Applying plan to **{target_sheet}** — starting extraction…",
        )

        node_log(logger, "node.exit", "plan_reuse_hitl_node", thread_id,
                 duration_ms=(_time.perf_counter() - _start) * 1000,
                 output_summary=["goto:extraction_node", f"sheet:{target_sheet}"])
        return Command(
            goto="extraction_node",
            update={
                "extraction_plan": new_plan,
                "reuse_target_sheet": None,
                "cir_document": None,
                "sidecar": None,
                "validation_result": None,
            },
        )

    except GraphInterrupt:
        raise
    except Exception as exc:
        logger.exception("plan_reuse_hitl_node failed")
        node_log(logger, "node.error", "plan_reuse_hitl_node",
                 config.get("configurable", {}).get("thread_id", "unknown"), error=str(exc))
        return Command(
            goto="chat_node",
            update={"reuse_target_sheet": None, "phase": "error", "error": str(exc)},
        )
