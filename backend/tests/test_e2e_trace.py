"""
Full-pipeline trace test — captures every log line to a single file.

Produces  backend/test_output/pipeline_trace_<YYYYMMDD_HHMMSS>.log

That file contains, in time order:
  - Python DEBUG/INFO/WARNING/ERROR logs from every src.* module
    (MCP calls, LLM rounds, state guards, warnings, errors)
  - Structured section headers for each pipeline phase
  - Full state delta at every node (not just phase name)
  - HITL pause/resume events
  - CSV preview at the end

Run (fast, no real AWS):
    MOCK_LLM=true pytest tests/test_e2e_trace.py -v -s

Run (real Bedrock + real MCP — requires .env):
    pytest tests/test_e2e_trace.py -v -s --timeout=600
"""

from __future__ import annotations

import asyncio
import io
import json
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import boto3
import pytest
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from moto import mock_aws

# ---------------------------------------------------------------------------
# Canned responses (same as test_e2e_live.py)
# ---------------------------------------------------------------------------

TEST_BUCKET = "test-e2e-trace-bucket"
TEST_S3_KEY = "trace-thread/inputs/rate-card.pdf"

_PLAN_RESPONSE: dict[str, Any] = {
    "tables": [
        {
            "table_id": 0,
            "doc_id": "inline:rate-card.pdf",
            "rate_type": "age_duration",
            "format_name": "navigator",
            "column_assignments": {"0": "age", "1": "gender", "2": "band",
                                   "3": "uw_class", "4": "duration", "5": "rate"},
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
    "extraction_timestamp": datetime(2026, 5, 15, 12, 0, 0).isoformat(),
    "carrier_config_name": "navigator",
    "overall_confidence_score": 95.0,
}

_DOCUMENT_REF: dict[str, Any] = {
    "doc_id": "inline:rate-card.pdf",
    "filename": "rate-card.pdf",
    "type": "pdf",
    "s3_key": TEST_S3_KEY,
    "local_path": "/tmp/pdf_uploads/rate-card.pdf",
    "session_id": "trace-e2e-001",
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

_THREAD_CONFIG = {"configurable": {"thread_id": "trace-e2e-001"}}


# ---------------------------------------------------------------------------
# AWS fixture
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
# Trace logger setup
# ---------------------------------------------------------------------------


def _setup_trace_logger(log_path: Path) -> logging.FileHandler:
    """
    Attach a FileHandler to the root logger so every log line from every
    src.* module is written to log_path at DEBUG level.

    Returns the handler so the test can flush/close it when done.
    """
    log_path.parent.mkdir(exist_ok=True)

    fmt = logging.Formatter(
        fmt="%(asctime)s.%(msecs)03d  %(levelname)-8s  %(name)-40s  %(message)s",
        datefmt="%H:%M:%S",
    )
    fh = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)

    root = logging.getLogger()
    root.addHandler(fh)

    # Ensure src.* loggers emit at DEBUG (they default to WARNING in tests)
    for name in ["src.agent", "src.cir", "src.validation", "src.provenance",
                 "src.config", "src.db", "langchain", "langchain_mcp_adapters"]:
        logging.getLogger(name).setLevel(logging.DEBUG)

    return fh


# ---------------------------------------------------------------------------
# Helper: structured section writer (writes to file AND stdout)
# ---------------------------------------------------------------------------


class _Tracer:
    """Writes structured trace lines to both stdout and the log file."""

    def __init__(self, log_path: Path):
        self._path = log_path
        self._fh = log_path.open("a", encoding="utf-8")

    def _ts(self) -> str:
        return datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3]

    def _write(self, line: str):
        print(line)
        self._fh.write(line + "\n")
        self._fh.flush()

    def header(self, title: str):
        sep = "=" * 70
        self._write(f"\n{sep}")
        self._write(f"  {title}")
        self._write(sep)

    def section(self, label: str, value: Any = None):
        ts = self._ts()
        if value is None:
            self._write(f"[{ts}]  {label}")
        else:
            self._write(f"[{ts}]  {label}: {value}")

    def node(self, name: str, phase: str):
        ts = self._ts()
        sep = "-" * 70
        self._write(f"\n{sep}")
        self._write(f"[{ts}]  NODE  {name:<40}  phase={phase}")
        self._write(sep)

    def state_delta(self, update: dict):
        ts = self._ts()
        for key, val in update.items():
            if key == "messages":
                self._write(f"[{ts}]  STATE  messages=[{len(val)} msg(s)]")
            elif key == "cir_document" and isinstance(val, dict):
                atoms = val.get("atoms", [])
                self._write(f"[{ts}]  STATE  cir_document  source_file={val.get('source_file')}  atoms={len(atoms)}")
            elif key == "validation_result" and isinstance(val, dict):
                self._write(f"[{ts}]  STATE  validation_result  total={val.get('total_rows')}  flagged={val.get('flagged_count')}  flags={len(val.get('flags', []))}")
                for flag in val.get("flags", []):
                    if flag.get("severity") == "WARNING":
                        self._write(f"[{ts}]  STATE    WARNING: {flag.get('message', flag)}")
            elif key == "extraction_plan" and isinstance(val, dict):
                tables = val.get("tables", [])
                rules = val.get("join_rules", [])
                self._write(f"[{ts}]  STATE  extraction_plan  tables={len(tables)}  join_rules={len(rules)}")
                for t in tables:
                    self._write(f"[{ts}]  STATE    table {t.get('table_id')}  doc={t.get('doc_id')}  rate_type={t.get('rate_type')}  cols={list(t.get('column_assignments', {}).values())}")
                for r in rules:
                    self._write(f"[{ts}]  STATE    join_rule  factor_doc={r.get('factor_doc_id')}  factor_type={r.get('factor_doc_type')}  op={r.get('operation')}")
            elif key == "documents" and isinstance(val, list):
                self._write(f"[{ts}]  STATE  documents={[d.get('doc_id', d.get('filename')) for d in val]}")
            elif key == "error" and val:
                self._write(f"[{ts}]  STATE  ERROR: {val}")
            else:
                short = str(val)[:120]
                self._write(f"[{ts}]  STATE  {key}={short}")

    def hitl(self, action: str, response: str):
        ts = self._ts()
        self._write(f"[{ts}]  HITL   action={action}  -> auto-responded: {response}")

    def close(self):
        self._fh.close()


# ---------------------------------------------------------------------------
# Main trace test
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_e2e_full_pipeline_with_trace():
    """
    Full pipeline trace: every node, state transition, log line, and HITL event
    written to backend/test_output/pipeline_trace_<timestamp>.log.
    """
    use_mock_llm = os.environ.get("MOCK_LLM", "").lower() in ("1", "true", "yes")

    ts_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    output_dir = Path(__file__).parent.parent / "test_output"
    output_dir.mkdir(exist_ok=True)
    log_path = output_dir / f"pipeline_trace_{ts_str}.log"

    # Wire Python logging -> file
    log_fh = _setup_trace_logger(log_path)
    tracer = _Tracer(log_path)

    tracer.header(f"PIPELINE TRACE  {'(MOCK_LLM)' if use_mock_llm else '(real Bedrock)'}")
    tracer.section("Log file", log_path)
    tracer.section("Thread", _THREAD_CONFIG["configurable"]["thread_id"])
    tracer.section("S3 key", TEST_S3_KEY)
    tracer.section("Mock LLM", use_mock_llm)

    with mock_aws():
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket=TEST_BUCKET)
        s3.put_object(Bucket=TEST_BUCKET, Key=TEST_S3_KEY, Body=b"%PDF-1.4 fake")

        tracer.section("S3 upload", f"s3://{TEST_BUCKET}/{TEST_S3_KEY}  (fake PDF bytes)")

        from src.agent.graph import compile_graph
        graph = compile_graph(MemorySaver())

        # --- CopilotKit shims ---
        async def _emit_state(*args, **kwargs):
            state = args[1] if len(args) > 1 else kwargs.get("state", args[0] if args else {})
            if isinstance(state, dict):
                phase = state.get("phase", "?")
                tracer.section(f"emit_state  phase={phase}")

        async def _emit_message(*args, **kwargs):
            msg = args[1] if len(args) > 1 else kwargs.get("message", args[0] if args else "")
            tracer.section("emit_message", str(msg)[:160])

        def _auto_interrupt(action: str = "", args: dict = None, **_):
            if action == "confirmExtractionPlan":
                resp = '{"action": "confirmed"}'
            elif action == "approveAndExport":
                resp = '{"action": "approved"}'
            elif action == "clarifyQuestions":
                resp = '{"answers": {}}'
            else:
                resp = '{"action": "confirmed"}'
            tracer.hitl(action, resp)
            return (resp, [])

        emit_state_mock = AsyncMock(side_effect=_emit_state)
        emit_msg_mock = AsyncMock(side_effect=_emit_message)
        interrupt_mock = MagicMock(side_effect=_auto_interrupt)

        mock_targets: list[tuple[str, Any]] = [
            ("src.agent.nodes.chat.copilotkit_emit_state", emit_state_mock),
            ("src.agent.nodes.ingest.copilotkit_emit_state", emit_state_mock),
            ("src.agent.nodes.ingest.copilotkit_emit_message", emit_msg_mock),
            ("src.agent.nodes.ingest.copilotkit_emit_tool_call", AsyncMock()),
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
            tracer.section("LLM mode", "MOCKED — using canned plan + extraction responses")
            llm_mocks = [
                ("src.agent.nodes.plan._run_plan_generation", AsyncMock(return_value=(_PLAN_RESPONSE, None, {}))),
                ("src.agent.nodes.extract._run_extraction", AsyncMock(return_value=(_CIR_DOCUMENT, {}, []))),
            ]
        else:
            tracer.section("LLM mode", "REAL Bedrock (set MOCK_LLM=true for fast mode)")

        tracer.header("PIPELINE STREAM START")

        last_node = "START"
        last_state: dict[str, Any] = {}
        exc_to_raise = None

        async def _stream_turn(input_state, patches):
            nonlocal last_node, last_state, exc_to_raise
            with _apply_patches(patches):
                try:
                    async for chunk in graph.astream(
                        input_state, _THREAD_CONFIG, stream_mode="updates"
                    ):
                        for node_name, update in chunk.items():
                            update = update or {}
                            phase = update.get("phase", last_state.get("phase", "?"))
                            tracer.node(node_name, phase)
                            tracer.state_delta(update)
                            last_node = node_name
                            last_state = {**last_state, **update}
                except Exception as exc:
                    tracer.header("PIPELINE EXCEPTION")
                    tracer.section("Last node", last_node)
                    tracer.section("Last phase", last_state.get("phase", "unknown"))
                    tracer.section("Exception", f"{type(exc).__name__}: {exc}")
                    exc_to_raise = exc

        # Turn 1: upload → ingest → parks at chat_node waiting for user intent
        await _stream_turn(_INITIAL_STATE, mock_targets + llm_mocks)

        # Turn 2: user sends extraction intent if graph stopped at plan_ready
        if not exc_to_raise and last_state.get("phase") == "plan_ready":
            tracer.header("PIPELINE STREAM — TURN 2 (extraction intent)")
            from langchain_core.messages import HumanMessage as _HM
            intent_state = {
                **last_state,
                "messages": list(last_state.get("messages", [])) + [_HM(content="Extract all rates")],
            }
            await _stream_turn(intent_state, mock_targets + llm_mocks)

        tracer.header("PIPELINE RESULT")
        tracer.section("Final node", last_node)
        tracer.section("Final phase", last_state.get("phase", "unknown"))
        if last_state.get("error"):
            tracer.section("Error", last_state["error"])

        if exc_to_raise:
            log_fh.flush()
            tracer.close()
            pytest.fail(
                f"Pipeline raised {type(exc_to_raise).__name__}: {exc_to_raise}\n"
                f"Full trace: {log_path}"
            )

        assert last_state.get("phase") == "exported", (
            f"Pipeline ended in phase='{last_state.get('phase')}' at node='{last_node}'. "
            f"error={last_state.get('error')}\nFull trace: {log_path}"
        )

        # --- download + save CSV ---
        output_key = last_state.get("output_s3_key", "")
        if output_key:
            csv_bytes = s3.get_object(Bucket=TEST_BUCKET, Key=output_key)["Body"].read()
            csv_path = output_dir / "rate_file.csv"
            csv_path.write_bytes(csv_bytes)

            lines = csv_bytes.decode(errors="replace").splitlines()
            tracer.header("OUTPUT CSV")
            tracer.section("File", csv_path)
            tracer.section("S3 key", output_key)
            tracer.section("Size", f"{len(csv_bytes)} bytes  |  {len(lines) - 1} data rows")
            tracer.section("Header", lines[0] if lines else "(empty)")
            for row in lines[1:4]:
                tracer.section("Row", row)

        tracer.header("COMPLETE")
        tracer.section("Trace file", log_path)
        tracer.section("Result", "PASS")

    log_fh.flush()
    log_fh.close()
    tracer.close()

    print(f"\n\nTrace written to: {log_path}")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class _apply_patches:
    def __init__(self, targets: list[tuple[str, Any]]):
        self._patchers = [patch(target, new=mock) for target, mock in targets]

    def __enter__(self):
        for p in self._patchers:
            p.start()
        return self

    def __exit__(self, *args):
        for p in self._patchers:
            p.stop()
