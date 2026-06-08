"""
AgentState — shared state for the rate-extraction LangGraph graph.

Extends CopilotKitState so phase transitions and tool calls are streamed
to the frontend via the AG-UI protocol.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal, Optional, Union

from copilotkit import CopilotKitState
from pydantic import BaseModel


class Phase(StrEnum):
    """All valid agent lifecycle phases.

    Values are kept in sync with the frontend via scripts/generate_phases.py.
    """

    IDLE = "idle"
    PARSING = "parsing"
    PLAN_GENERATING = "plan_generating"
    PLAN_READY = "plan_ready"
    EXTRACTING = "extracting"
    REVIEW_READY = "review_ready"
    APPROVED = "approved"
    EXPORTING = "exporting"
    EXPORTED = "exported"
    ERROR = "error"


class HITLResponse(BaseModel):
    """Normalises CopilotKit HITL responses.

    Accepts both the object form ``{"action": "approved"}`` sent by CopilotKit
    and the legacy string form ``"approved"`` so either works transparently.
    """

    action: Literal["confirmed", "approved", "rejected", "corrections"]
    text: Optional[str] = None

    @classmethod
    def parse(cls, raw: Union[dict, str]) -> "HITLResponse":
        if isinstance(raw, dict):
            return cls.model_validate(raw)
        return cls.model_validate({"action": raw})


class DocumentRef(BaseModel):
    doc_id: str
    filename: str
    type: Literal["pdf", "excel"]
    s3_key: str
    local_path: str
    session_id: str = ""
    page_count: int = 0
    table_count: int = 0
    sheet_names: list[str] = []
    # PDF only: per-table header/dimension summary for the ingest summary card
    table_summaries: list[dict] = []


class AgentState(CopilotKitState):
    # Session lifecycle phase.
    # idle → parsing → plan_ready → extracting → review_ready → approved → exported → error
    phase: str = "idle"

    # Raw S3 keys from the frontend upload (1..N files)
    s3_keys: list[str] = []

    # Documents parsed by ingest_node via MCP servers (serialised as dicts)
    documents: list[dict] = []

    # Extraction plan produced by plan_generation_node
    extraction_plan: Optional[dict[str, Any]] = None

    # Fully built CIRDocument (serialised as dict for JSON-compatibility)
    cir_document: Optional[dict[str, Any]] = None

    # ProvenanceSidecar (provenance_id → ProvenanceRecord dict)
    sidecar: Optional[dict[str, Any]] = None

    # Validation summary produced by the extraction node
    validation_result: Optional[dict[str, Any]] = None

    # S3 key of the exported LifePRO CSV
    output_s3_key: Optional[str] = None

    # Presigned GET URL (24 h TTL) for the exported CSV
    download_url: Optional[str] = None

    # Number of plan correction cycles (capped at 5, independent of rejection_count)
    plan_correction_count: int = 0

    # Total MCP + skill tool calls used during plan_generation_node (all rounds combined)
    plan_tool_call_count: int = 0

    # Number of rate table rejection + re-extraction cycles (capped at 5, independent of plan_correction_count)
    rejection_count: int = 0

    # Rejection feedback text from approval_hitl_node; read by plan_generation_node on the next pass
    rejection_feedback: Optional[str] = None

    # Clarification questions written by plan_generation_node; cleared by plan_clarification_hitl_node
    pending_clarification_questions: Optional[list[dict[str, Any]]] = None

    # Clarification answers written by plan_clarification_hitl_node; cleared by plan_generation_node after injection
    pending_clarification_answers: Optional[dict[str, str]] = None

    # Actuary's extraction intent captured by pre_plan_hitl_node; persists for the full session
    pre_plan_user_intent: Optional[dict[str, Any]] = None

    # Authenticated user identifier (propagated from frontend via AG-UI config)
    user_id: Optional[str] = None

    # Model ID for LLM calls — overrides config default when set by the frontend
    model_id: Optional[str] = None

    # Target sheet name for plan reuse (set by chat_node when reuse intent detected)
    reuse_target_sheet: Optional[str] = None

    # Human-readable error message; set by any node on failure
    error: Optional[str] = None

    # Progress message shown in the frontend status bar during long-running nodes
    progress_message: Optional[str] = None

    # Render state for UI cards — persisted so they survive reconnects/refreshes
    render_summary_card: Optional[dict[str, Any]] = None
    render_extraction_plan: Optional[dict[str, Any]] = None
    render_rate_table: Optional[dict[str, Any]] = None

    # Live intermediate steps emitted per tool call for frontend display
    # Each entry: {"label": str, "detail": str | None, "status": "running" | "done" | "error"}
    agent_steps: list[dict] = []
