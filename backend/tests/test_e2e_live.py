"""
Live E2E diagnostic test for the rate-extraction LangGraph pipeline.

Streams graph.astream() so every node's phase transition is printed in real time.
Automatically handles all 3 HITL interrupts (no browser required).
Saves the final LifePRO CSV to backend/test_output/rate_file.csv.

Run modes:
  # Semi-live: real DB (if DATABASE_URL set) + real Bedrock + mocked S3
  pytest tests/test_e2e_live.py -v -s

  # Fully mocked: no real AWS calls, fast and deterministic
  MOCK_LLM=true pytest tests/test_e2e_live.py -v -s

The -s flag is essential — it lets the timestamped node stream print to stdout.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import boto3
import pytest
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from moto import mock_aws

# ---------------------------------------------------------------------------
# Shared constants — reuse canned data from the existing E2E test
# ---------------------------------------------------------------------------

TEST_BUCKET = "test-e2e-bucket"
TEST_S3_KEY = "test-thread/inputs/rate-card.pdf"

_PLAN_RESPONSE: dict[str, Any] = {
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

_DOCUMENT_REF: dict[str, Any] = {
    "doc_id": "inline:rate-card.pdf",
    "filename": "rate-card.pdf",
    "type": "pdf",
    "s3_key": TEST_S3_KEY,
    "local_path": "/tmp/pdf_uploads/rate-card.pdf",
    "session_id": "live-e2e-001",
    "page_count": 5,
    "table_count": 3,
    "sheet_names": [],
}

_INITIAL_STATE: dict[str, Any] = {
    "messages": [HumanMessage(content="start extraction")],
    "s3_keys": [TEST_S3_KEY],
    "phase": "idle",
    "documents": [],
    "plan_correction_count": 0,
}

_THREAD_CONFIG = {"configurable": {"thread_id": "live-e2e-001"}}

# ---------------------------------------------------------------------------
# AWS environment fixture — always mocked to avoid real S3 charges
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# Core diagnostic test
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_live_e2e_full_pipeline():
    """
    Streams the full pipeline node-by-node and prints every phase transition.

    Each line of output shows:
      [HH:MM:SS.mmm] NODE: <node_name>  ->  phase=<phase>
      [HH:MM:SS.mmm] STATE  phase=<phase>  keys=[...]
      [HH:MM:SS.mmm] MSG    <first 120 chars>
      [HH:MM:SS.mmm] HITL   action=<action>  -> auto-responding

    On failure the last node and last phase are printed before the exception re-raises.
    On success the LifePRO CSV is saved to backend/test_output/rate_file.csv.
    """
    use_mock_llm = os.environ.get("MOCK_LLM", "").lower() in ("1", "true", "yes")

    with mock_aws():
        # Seed the input PDF in mock S3
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket=TEST_BUCKET)
        s3.put_object(Bucket=TEST_BUCKET, Key=TEST_S3_KEY, Body=b"%PDF-1.4 fake")

        from src.agent.graph import compile_graph

        graph = compile_graph(MemorySaver())

        # --- event capture ---
        events: list[dict] = []

        async def _emit_state(*args, **kwargs):
            # Called as copilotkit_emit_state(config, state_dict)
            state = args[1] if len(args) > 1 else kwargs.get("state", args[0] if args else {})
            if not isinstance(state, dict):
                state = {}
            ts = _ts()
            phase = state.get("phase", "?")
            keys = [k for k, v in state.items() if v is not None]
            print(f"[{ts}] STATE  phase={phase}  keys={keys}")
            events.append({"type": "state", "phase": phase, "ts": ts})

        async def _emit_message(*args, **kwargs):
            # Called as copilotkit_emit_message(config, message) or (message=...)
            message = args[1] if len(args) > 1 else kwargs.get("message", args[0] if args else "")
            ts = _ts()
            print(f"[{ts}] MSG    {str(message)[:120]}")
            events.append({"type": "message", "text": str(message), "ts": ts})

        def _auto_interrupt(action: str = "", args: dict = None, **_):
            # copilotkit_interrupt is synchronous and returns (answer_str, msgs_list)
            ts = _ts()
            print(f"[{ts}] HITL   action={action}  -> auto-responding")
            if action == "confirmExtractionPlan":
                return ('{"action": "confirmed"}', [])
            if action == "approveAndExport":
                return ('{"action": "approved"}', [])
            if action == "clarifyQuestions":
                return ('{"answers": {}}', [])
            return ('{"action": "confirmed"}', [])

        emit_state_mock = AsyncMock(side_effect=_emit_state)
        emit_msg_mock = AsyncMock(side_effect=_emit_message)
        interrupt_mock = MagicMock(side_effect=_auto_interrupt)

        mock_targets: list[tuple[str, Any]] = [
            ("src.agent.nodes.chat.copilotkit_emit_state", emit_state_mock),
            ("src.agent.nodes.ingest.copilotkit_emit_state", emit_state_mock),
            ("src.agent.nodes.ingest.copilotkit_emit_message", emit_msg_mock),
            ("src.agent.nodes.ingest.copilotkit_emit_tool_call", AsyncMock()),
            # Always mock PDF parsing — avoids Java/MCP dependency in all modes
            ("src.agent.nodes.ingest._parse_all_documents", AsyncMock(return_value=[_DOCUMENT_REF])),
            ("src.agent.nodes.plan.copilotkit_emit_state", emit_state_mock),
            ("src.agent.nodes.plan.copilotkit_emit_message", emit_msg_mock),
            ("src.agent.nodes.extract.copilotkit_emit_state", emit_state_mock),
            ("src.agent.nodes.extract.copilotkit_emit_tool_call", AsyncMock()),
            ("src.agent.nodes.export.copilotkit_emit_state", emit_state_mock),
            ("src.agent.nodes.export.copilotkit_emit_message", emit_msg_mock),
            ("src.agent.nodes.plan.copilotkit_interrupt", interrupt_mock),
            ("src.agent.nodes.export.copilotkit_interrupt", interrupt_mock),
            ("src.agent.nodes.plan.capture_experience", AsyncMock()),
            ("src.agent.nodes.plan.upsert_user_preferences", AsyncMock()),
            ("src.agent.nodes.export.fire_background_reviewers", MagicMock()),
            ("src.agent.nodes.plan.fire_background_reviewers", MagicMock()),
        ]

        llm_mocks: list[tuple[str, Any]] = []
        if use_mock_llm:
            print("\n[CONFIG] MOCK_LLM=true — using canned plan + extraction responses")
            llm_mocks = [
                # _run_plan_generation returns (extraction_plan, clarification_questions, draft_plan)
                ("src.agent.nodes.plan._run_plan_generation", AsyncMock(return_value=(_PLAN_RESPONSE, None, {}))),
                ("src.agent.nodes.extract._run_extraction", AsyncMock(return_value=(_CIR_DOCUMENT, {}, []))),
            ]
        else:
            print("\n[CONFIG] Using real Bedrock LLM (set MOCK_LLM=true for fast mode)")

        async def _stream_graph(input_state, patches):
            """Stream graph.astream() with given patches; update last_node/last_state."""
            nonlocal last_node, last_state
            with _apply_patches(patches):
                try:
                    async for chunk in graph.astream(
                        input_state, _THREAD_CONFIG, stream_mode="updates"
                    ):
                        for node_name, update in chunk.items():
                            update = update or {}
                            ts = _ts()
                            phase = update.get("phase", last_state.get("phase", "?"))
                            print(f"\n{'=' * 60}")
                            print(f"[{ts}] NODE: {node_name:<35}  phase={phase}")
                            if update.get("error"):
                                print(f"  [ERROR] {update['error']}")
                            last_node = node_name
                            last_state = {**last_state, **update}
                except Exception as exc:
                    print(f"\n{'!' * 60}")
                    print(f"[FAILURE] Last node  : {last_node}")
                    print(f"[FAILURE] Last phase : {last_state.get('phase', 'unknown')}")
                    print(f"[FAILURE] Exception  : {type(exc).__name__}: {exc}")
                    print(f"{'!' * 60}")
                    raise

        last_node = "START"
        last_state: dict[str, Any] = {}

        print(f"\n{'=' * 60}")
        print("STARTING PIPELINE STREAM — TURN 1 (ingest)")
        print(f"{'=' * 60}")

        # Turn 1: upload → ingest → parks at chat_node waiting for user intent
        await _stream_graph(_INITIAL_STATE, mock_targets + llm_mocks)

        # After ingest the graph stops with phase=plan_ready — add extraction intent
        if last_state.get("phase") == "plan_ready":
            print(f"\n{'=' * 60}")
            print("STARTING PIPELINE STREAM — TURN 2 (extraction intent)")
            print(f"{'=' * 60}")

            intent_state = {
                **last_state,
                "messages": list(last_state.get("messages", [])) + [HumanMessage(content="Extract all rates")],
            }
            await _stream_graph(intent_state, mock_targets + llm_mocks)

        # --- assertions ---
        assert last_state.get("phase") == "exported", (
            f"Pipeline ended in phase='{last_state.get('phase')}' at node='{last_node}'. "
            f"error={last_state.get('error')}"
        )
        assert last_state.get("output_s3_key"), "No output_s3_key in final state"
        assert last_state.get("download_url"), "No download_url in final state"

        # --- save CSV locally ---
        output_key = last_state["output_s3_key"]
        csv_bytes = s3.get_object(Bucket=TEST_BUCKET, Key=output_key)["Body"].read()

        output_dir = Path(__file__).parent.parent / "test_output"
        output_dir.mkdir(exist_ok=True)
        output_path = output_dir / "rate_file.csv"
        output_path.write_bytes(csv_bytes)

        print(f"\n{'=' * 60}")
        print(f"[OUTPUT] Rate file saved -> {output_path}")
        print(f"[OUTPUT] S3 key         : {output_key}")
        print(f"[OUTPUT] Size           : {len(csv_bytes)} bytes")
        print(f"[OUTPUT] Preview (first 500 bytes):")
        print(csv_bytes[:500].decode(errors="replace"))
        print(f"{'=' * 60}")

        print(f"\n[SUMMARY] Nodes visited (in order):")
        node_sequence = [e for e in events if e["type"] == "state"]
        for i, e in enumerate(node_sequence, 1):
            print(f"  {i:2d}. phase={e['phase']}  at={e['ts']}")

        print(f"\n[RESULT] PASS — pipeline completed in phase=exported")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _ts() -> str:
    return datetime.utcnow().strftime("%H:%M:%S.%f")[:-3]


class _apply_patches:
    """Context manager that stacks multiple unittest.mock.patch calls."""

    def __init__(self, targets: list[tuple[str, Any]]):
        self._patchers = [patch(target, new=mock) for target, mock in targets]

    def __enter__(self):
        for p in self._patchers:
            p.start()
        return self

    def __exit__(self, *args):
        for p in self._patchers:
            p.stop()
