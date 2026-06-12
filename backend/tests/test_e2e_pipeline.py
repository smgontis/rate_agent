"""
E2E pipeline tests — Steps 2 and 3 from the test plan.

Drives the complete LangGraph graph in Python with no browser and no live AWS:
  - test_full_pipeline_auto_approve  : full flow, both HITLs auto-approved
  - test_full_pipeline_rejection_loops_back : approval rejected → review_ready
  - test_correction_limit_routes_start_over  : 10 corrections → start_over_node
  - test_correction_confirm_before_limit     : confirm on attempt 9 → extraction

All tests use InMemorySaver (no Postgres) and mock every external call
(MCP, Bedrock, S3, copilotkit runtime functions, DB tool calls).
"""

from __future__ import annotations

import contextlib
import json
from datetime import datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import boto3
import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from moto import mock_aws

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

TEST_BUCKET = "test-e2e-bucket"

_DOCUMENT_REF: dict[str, Any] = {
    "doc_id": "inline:rate-card.pdf",
    "filename": "rate-card.pdf",
    "type": "pdf",
    "s3_key": "test-thread/inputs/rate-card.pdf",
    "local_path": "/tmp/pdf_uploads/rate-card.pdf",
    "session_id": "test-e2e-001",
    "page_count": 5,
    "table_count": 3,
    "sheet_names": [],
}

_PLAN_RESPONSE = json.dumps(
    {
        "tables": [
            {
                "table_id": 0,
                "doc_id": "inline:rate-card.pdf",
                "rate_type": "age_duration",
                "format_name": "navigator",
                "column_assignments": {
                    "0": "age",
                    "1": "gender",
                    "2": "band",
                    "3": "uw_class",
                    "4": "duration",
                    "5": "rate",
                },
                "confidence": 0.95,
                "needs_clarification": False,
            }
        ],
        "join_rules": [],
        "unknowns": [],
        "summary_card": {
            "source_files": ["rate-card.pdf"],
            "table_count": 1,
            "rate_types": ["age_duration"],
            "confidence_score": 95.0,
        },
    }
)

_CIR_DOCUMENT: dict[str, Any] = {
    "atoms": [
        {
            "schema_type": "age_duration",
            "rate_id": "SAMPLEID",
            "rate_type": "CV",
            "age": 45,
            "gender": "M",
            "band": 1,
            "uw_class": "S",
            "duration": 1,
            "rate": 0.0694,
            "provenance_id": None,
            "validation_flags": [],
        }
    ],
    "source_file": "rate-card.pdf",
    "extraction_timestamp": datetime(2026, 5, 7, 12, 0, 0).isoformat(),
    "carrier_config_name": "navigator",
    "overall_confidence_score": 95.0,
}

_VALIDATION_RESULT: dict[str, Any] = {
    "total_rows": 1,
    "flagged_count": 0,
    "flags": [],
}

_INITIAL_STATE: dict[str, Any] = {
    "messages": [HumanMessage(content="start extraction")],
    "s3_keys": ["test-thread/inputs/rate-card.pdf"],
    "phase": "idle",
    "documents": [],
    "plan_correction_count": 0,
}

_THREAD_CONFIG = {"configurable": {"thread_id": "test-e2e-001"}}


@pytest.fixture(autouse=True)
def _aws_env(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("BUCKET_NAME", TEST_BUCKET)
    monkeypatch.setenv("OUTPUT_PREFIX", "output/")
    monkeypatch.setenv("USE_INLINE_PDF", "true")
    from src.config import config as _cfg
    monkeypatch.setattr(_cfg, "bucket_name", TEST_BUCKET)
    monkeypatch.setattr(_cfg, "s3_outputs_prefix", "outputs")
    monkeypatch.setattr(_cfg, "use_inline_pdf", True)


def _compile_graph():
    from src.agent.graph import compile_graph
    return compile_graph(MemorySaver())


# ---------------------------------------------------------------------------
# Step 2 — Full pipeline, both HITLs auto-approved
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_full_pipeline_auto_approve():
    """Happy path: upload → ingest → user intent → plan → confirm → extract → approve → export.

    Two-turn flow: first turn ingests documents and waits for user extraction intent;
    second turn provides intent and drives the full pipeline to completion.
    """
    with mock_aws():
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket=TEST_BUCKET)
        s3.put_object(Bucket=TEST_BUCKET, Key="test-thread/inputs/rate-card.pdf", Body=b"%PDF-1.4 fake")

        graph = _compile_graph()

        common_patches = [
            patch("src.agent.nodes.chat.copilotkit_emit_state", new_callable=AsyncMock),
            patch("src.agent.nodes.ingest.copilotkit_emit_state", new_callable=AsyncMock),
            patch("src.agent.nodes.ingest.copilotkit_emit_message", new_callable=AsyncMock),
            patch("src.agent.nodes.ingest.copilotkit_emit_tool_call", new_callable=AsyncMock),
            patch("src.agent.nodes.ingest._parse_all_documents", new_callable=AsyncMock, return_value=[_DOCUMENT_REF]),
            patch("src.agent.nodes.plan.copilotkit_emit_state", new_callable=AsyncMock),
            patch("src.agent.nodes.plan.copilotkit_emit_message", new_callable=AsyncMock),
            patch("src.agent.nodes.extract.copilotkit_emit_state", new_callable=AsyncMock),
            patch("src.agent.nodes.extract.copilotkit_emit_tool_call", new_callable=AsyncMock),
            patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock),
            patch("src.agent.nodes.export.copilotkit_emit_message", new_callable=AsyncMock),
            patch("src.agent.nodes.plan.copilotkit_interrupt", return_value=(json.dumps({"action": "confirmed"}), [])),
            patch("src.agent.nodes.export.copilotkit_interrupt", return_value=(json.dumps({"action": "approved"}), [])),
            patch("src.agent.nodes.plan._run_plan_generation", new_callable=AsyncMock, return_value=(json.loads(_PLAN_RESPONSE), None, {})),
            patch("src.agent.nodes.extract._run_extraction", new_callable=AsyncMock, return_value=(_CIR_DOCUMENT, {}, [])),
            patch("src.agent.nodes.plan.capture_experience", new_callable=AsyncMock),
            patch("src.agent.nodes.plan.upsert_user_preferences", new_callable=AsyncMock),
            patch("src.agent.nodes.export.fire_background_reviewers"),
            patch("src.agent.nodes.plan.fire_background_reviewers"),
        ]

        # Turn 1: upload → ingest → chat parks waiting for user intent
        with contextlib.ExitStack() as stack:
            for p in common_patches:
                stack.enter_context(p)
            turn1 = await graph.ainvoke(_INITIAL_STATE, _THREAD_CONFIG)

        assert turn1["phase"] == "plan_ready", f"After ingest, expected plan_ready, got {turn1['phase']}"

        # Turn 2: user sends extraction intent → plan → confirm → extract → approve → export
        from langchain_core.messages import HumanMessage as _HM
        intent_state = {**turn1, "messages": list(turn1.get("messages", [])) + [_HM(content="Extract all rates")]}

        with contextlib.ExitStack() as stack:
            for p in common_patches:
                stack.enter_context(p)
            result = await graph.ainvoke(intent_state, _THREAD_CONFIG)

    assert result["phase"] == "exported", f"Expected 'exported', got '{result['phase']}'. error={result.get('error')}"
    assert result["output_s3_key"] is not None
    assert result["output_s3_key"].endswith(".csv")
    assert result["download_url"] is not None
    assert result["download_url"].startswith("https://") or result["download_url"].startswith("http://")
    assert result["cir_document"] is not None
    assert result["plan_correction_count"] == 0


@pytest.mark.asyncio
async def test_full_pipeline_approval_rejected_loops_to_review():
    """Approval rejected → routes back to plan_generation_node (Theme 1), second approval succeeds.

    Two-turn flow: turn 1 ingests; turn 2 drives plan → extract → reject → re-plan → extract → approve.
    """
    with mock_aws():
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket=TEST_BUCKET)
        s3.put_object(Bucket=TEST_BUCKET, Key="test-thread/inputs/rate-card.pdf", Body=b"%PDF-1.4 fake")

        graph = _compile_graph()

        base_patches = [
            patch("src.agent.nodes.chat.copilotkit_emit_state", new_callable=AsyncMock),
            patch("src.agent.nodes.ingest.copilotkit_emit_state", new_callable=AsyncMock),
            patch("src.agent.nodes.ingest.copilotkit_emit_message", new_callable=AsyncMock),
            patch("src.agent.nodes.ingest.copilotkit_emit_tool_call", new_callable=AsyncMock),
            patch("src.agent.nodes.ingest._parse_all_documents", new_callable=AsyncMock, return_value=[_DOCUMENT_REF]),
            patch("src.agent.nodes.plan.copilotkit_emit_state", new_callable=AsyncMock),
            patch("src.agent.nodes.plan.copilotkit_emit_message", new_callable=AsyncMock),
            patch("src.agent.nodes.extract.copilotkit_emit_state", new_callable=AsyncMock),
            patch("src.agent.nodes.extract.copilotkit_emit_tool_call", new_callable=AsyncMock),
            patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock),
            patch("src.agent.nodes.export.copilotkit_emit_message", new_callable=AsyncMock),
            patch("src.agent.nodes.plan._run_plan_generation", new_callable=AsyncMock, return_value=(json.loads(_PLAN_RESPONSE), None, {})),
            patch("src.agent.nodes.extract._run_extraction", new_callable=AsyncMock, return_value=(_CIR_DOCUMENT, {}, [])),
            patch("src.agent.nodes.plan.capture_experience", new_callable=AsyncMock),
            patch("src.agent.nodes.plan.upsert_user_preferences", new_callable=AsyncMock),
            patch("src.agent.nodes.export.fire_background_reviewers"),
            patch("src.agent.nodes.plan.fire_background_reviewers"),
        ]

        # Turn 1: upload → ingest → parks at plan_ready
        with contextlib.ExitStack() as stack:
            for p in base_patches:
                stack.enter_context(p)
            stack.enter_context(patch("src.agent.nodes.plan.copilotkit_interrupt", return_value=(json.dumps({"action": "confirmed"}), [])))
            stack.enter_context(patch("src.agent.nodes.export.copilotkit_interrupt", return_value=(json.dumps({"action": "approved"}), [])))
            turn1 = await graph.ainvoke(_INITIAL_STATE, _THREAD_CONFIG)

        assert turn1["phase"] == "plan_ready", f"After ingest, expected plan_ready, got {turn1['phase']}"

        # Turn 2: user sends intent → first approval rejected → re-plan → second approval approved
        from langchain_core.messages import HumanMessage as _HM
        intent_state = {**turn1, "messages": list(turn1.get("messages", [])) + [_HM(content="Extract all rates")]}

        export_responses = iter([
            (json.dumps({"action": "rejected", "text": "fix the rates"}), []),
            (json.dumps({"action": "approved"}), []),
        ])

        with contextlib.ExitStack() as stack:
            for p in base_patches:
                stack.enter_context(p)
            stack.enter_context(patch("src.agent.nodes.plan.copilotkit_interrupt", return_value=(json.dumps({"action": "confirmed"}), [])))
            stack.enter_context(patch("src.agent.nodes.export.copilotkit_interrupt", side_effect=export_responses))
            result = await graph.ainvoke(intent_state, _THREAD_CONFIG)

    # After rejection, graph re-plans and re-extracts, then gets approved on second attempt
    assert result["phase"] == "exported", f"Expected 'exported' after rejection+retry, got '{result['phase']}'"
    assert result.get("rejection_count", 0) == 1


# ---------------------------------------------------------------------------
# Step 3 — Correction counter boundary
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_correction_limit_routes_start_over():
    """5 corrections → plan_confirmation_hitl_node routes to start_over_node."""
    from src.agent.nodes.plan import plan_confirmation_hitl_node
    from langgraph.types import Command

    state: dict[str, Any] = {
        "plan_correction_count": 5,
        "extraction_plan": {"tables": [], "summary_card": {}},
        "copilotkit": {},
    }
    config = MagicMock()
    config.get = MagicMock(return_value={})

    with (
        patch("src.agent.nodes.plan.copilotkit_emit_state", new_callable=AsyncMock),
        patch("src.agent.nodes.plan.copilotkit_interrupt", new_callable=AsyncMock) as mock_interrupt,
    ):
        result = await plan_confirmation_hitl_node(state, config)

    mock_interrupt.assert_not_called()
    assert isinstance(result, Command)
    assert result.goto == "start_over_node"


@pytest.mark.asyncio
async def test_correction_confirm_on_fourth_attempt_does_not_start_over():
    """plan_correction_count=4, user confirms → goto extraction_node (NOT start_over_node)."""
    from src.agent.nodes.plan import plan_confirmation_hitl_node
    from langgraph.types import Command

    state: dict[str, Any] = {
        "plan_correction_count": 4,
        "extraction_plan": {"tables": [], "summary_card": {}},
        "copilotkit": {},
    }
    config = MagicMock()
    config.get = MagicMock(return_value={})

    with (
        patch("src.agent.nodes.plan.copilotkit_emit_state", new_callable=AsyncMock),
        patch("src.agent.nodes.plan.copilotkit_emit_message", new_callable=AsyncMock),
        patch("src.agent.nodes.plan.copilotkit_interrupt", return_value=(json.dumps({"action": "confirmed"}), [])),
        patch("src.agent.nodes.plan.capture_experience", new_callable=AsyncMock),
        patch("src.agent.nodes.plan.upsert_user_preferences", new_callable=AsyncMock),
    ):
        result = await plan_confirmation_hitl_node(state, config)

    assert isinstance(result, Command)
    assert result.goto == "extraction_node", f"Expected extraction_node, got {result.goto}"


@pytest.mark.asyncio
async def test_correction_count_increments_on_each_correction():
    """Each correction response increments plan_correction_count by exactly 1."""
    from src.agent.nodes.plan import plan_confirmation_hitl_node
    from langgraph.types import Command

    for start_count in (0, 1, 3):
        state: dict[str, Any] = {
            "plan_correction_count": start_count,
            "extraction_plan": {"tables": [], "summary_card": {}},
            "copilotkit": {},
        }
        config = MagicMock()
        config.get = MagicMock(return_value={})

        with (
            patch("src.agent.nodes.plan.copilotkit_emit_state", new_callable=AsyncMock),
            patch("src.agent.nodes.plan.copilotkit_emit_message", new_callable=AsyncMock),
            patch(
                "src.agent.nodes.plan.copilotkit_interrupt",
                return_value=(json.dumps({"action": "corrections", "text": "fix column 3"}), []),
            ),
            patch("src.agent.nodes.plan.capture_experience", new_callable=AsyncMock),
        ):
            result = await plan_confirmation_hitl_node(state, config)

        assert isinstance(result, Command)
        assert result.goto == "plan_generation_node"
        assert result.update["plan_correction_count"] == start_count + 1, (
            f"Started at {start_count}, expected {start_count + 1}, got {result.update['plan_correction_count']}"
        )
