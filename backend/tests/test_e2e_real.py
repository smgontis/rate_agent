"""
Real-data E2E diagnostic test — uses the actual Excel rate file, real S3, real Bedrock, real MCP.

What this test does differently from test_e2e_live.py:
  - Uploads the actual Excel file to real S3 (reads from Test data/ on disk)
  - Does NOT mock ingest, plan generation, or extraction — all run against real infra
  - Only mocks the CopilotKit browser protocol (emit_state, emit_message, interrupt)
    because we have no browser — the mocks just print and auto-respond
  - Streams every node with timestamps so you see exactly where the pipeline stalls
  - Writes a full DEBUG-level trace log to backend/test_output/pipeline_trace_real_<ts>.log

Prerequisites (all loaded automatically from backend/.env):
  - BUCKET_NAME — real S3 bucket
  - LAMBDA_MCP_URL or EXCEL_MCP_URL — MCP endpoint for Excel parsing
  - AWS credentials (profile or env) with S3 + Bedrock access

Run:
  cd backend && pytest tests/test_e2e_real.py -v -s --timeout=600

The -s flag is essential to see the real-time node stream.
--timeout=600 allows up to 10 minutes for Bedrock plan generation.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import boto3
import pytest
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import MemorySaver

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Trace helpers
# ---------------------------------------------------------------------------


def _setup_trace_logger(log_path: Path) -> logging.FileHandler:
    """Attach a DEBUG FileHandler to the root logger, writing to log_path."""
    log_path.parent.mkdir(exist_ok=True)
    fmt = logging.Formatter(
        fmt="%(asctime)s.%(msecs)03d  %(levelname)-8s  %(name)-50s  %(message)s",
        datefmt="%H:%M:%S",
    )
    fh = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)
    logging.getLogger().addHandler(fh)
    for name in [
        "src.agent", "src.cir", "src.validation", "src.provenance",
        "src.config", "src.db", "langchain", "langchain_mcp_adapters",
        "langchain_aws", "httpx",
    ]:
        logging.getLogger(name).setLevel(logging.DEBUG)
    return fh


class _Tracer:
    """Writes structured trace lines to both stdout and the log file."""

    def __init__(self, fh: logging.FileHandler, log_path: Path):
        self._fh = fh
        self._log_path = log_path

    def _ts(self) -> str:
        return datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3]

    def _write(self, line: str):
        print(line)
        # Write directly to the file handler's stream so it interleaves with log records
        self._fh.stream.write(line + "\n")
        self._fh.stream.flush()

    def header(self, title: str):
        sep = "=" * 72
        self._write(f"\n{sep}\n  {title}\n{sep}")

    def node(self, name: str, phase: str, elapsed: str):
        sep = "-" * 72
        ts = self._ts()
        self._write(f"\n{sep}")
        self._write(f"[{ts}]  NODE  {name:<42}  phase={phase}  (+{elapsed}s)")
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
                self._write(
                    f"[{ts}]  STATE  validation_result  "
                    f"total={val.get('total_rows')}  flagged={val.get('flagged_count')}  "
                    f"flags={len(val.get('flags', []))}"
                )
                for flag in val.get("flags", []):
                    sev = flag.get("severity", "")
                    msg = flag.get("message", str(flag))
                    self._write(f"[{ts}]  STATE    {sev}: {msg}")
            elif key == "extraction_plan" and isinstance(val, dict):
                tables = val.get("tables", [])
                rules = val.get("join_rules", [])
                self._write(f"[{ts}]  STATE  extraction_plan  tables={len(tables)}  join_rules={len(rules)}")
                for t in tables:
                    self._write(
                        f"[{ts}]  STATE    table {t.get('table_id')}  "
                        f"doc={t.get('doc_id')}  rate_type={t.get('rate_type')}  "
                        f"cols={list(t.get('column_assignments', {}).values())}"
                    )
                for r in rules:
                    self._write(
                        f"[{ts}]  STATE    join_rule  "
                        f"factor_doc={r.get('factor_doc_id')}  "
                        f"factor_type={r.get('factor_doc_type', '(not set)')}  "
                        f"op={r.get('operation')}"
                    )
            elif key == "documents" and isinstance(val, list):
                for d in val:
                    self._write(
                        f"[{ts}]  STATE  document  id={d.get('doc_id')}  "
                        f"type={d.get('type')}  sheets={d.get('sheet_names', [])}"
                    )
            elif key == "error" and val:
                self._write(f"[{ts}]  STATE  ERROR: {val}")
            else:
                short = str(val)[:160]
                self._write(f"[{ts}]  STATE  {key}={short}")

    def hitl(self, action: str, response: str):
        ts = self._ts()
        self._write(f"[{ts}]  HITL   action={action}  -> auto-responded: {response}")

    def emit(self, kind: str, text: str):
        ts = self._ts()
        self._write(f"[{ts}]  {kind}  {text[:200]}")

# ---------------------------------------------------------------------------
# Test data file — path relative to project root
# ---------------------------------------------------------------------------

_PROJECT_ROOT = Path(__file__).parent.parent.parent  # backend/tests/test_e2e_real.py -> LAI-1393/
_EXCEL_PATH = _PROJECT_ROOT / "Test data" / "2024 Annuitization Mortality with Improvement.xlsx"
_EXCEL_FILENAME = _EXCEL_PATH.name

# S3 key used for this test run — cleaned up after test
_S3_TEST_PREFIX = "e2e-real-test"
_S3_KEY = f"{_S3_TEST_PREFIX}/{_EXCEL_FILENAME}"

_THREAD_ID = "real-e2e-001"
_THREAD_CONFIG = {"configurable": {"thread_id": _THREAD_ID}}

_INITIAL_STATE: dict[str, Any] = {
    "messages": [HumanMessage(content="start extraction")],
    "s3_keys": [_S3_KEY],
    "phase": "idle",
    "documents": [],
    "plan_correction_count": 0,
}


# ---------------------------------------------------------------------------
# Skip guard — requires real infra to be configured
# ---------------------------------------------------------------------------


def _require_real_infra():
    """Skip the test early with a clear message if required config is missing."""
    from src.config import config

    missing = []
    if not config.bucket_name:
        missing.append("BUCKET_NAME")
    if not config.lambda_mcp_url and not config.excel_mcp_url:
        missing.append("LAMBDA_MCP_URL or EXCEL_MCP_URL")
    if missing:
        pytest.skip(f"Real-infra test skipped — missing: {', '.join(missing)}")

    if not _EXCEL_PATH.exists():
        pytest.skip(f"Test data file not found: {_EXCEL_PATH}")


# ---------------------------------------------------------------------------
# Real-data E2E test
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_real_data_e2e_full_pipeline():
    """
    Full pipeline with real Excel file, real S3, real Bedrock, real MCP.

    Writes a complete DEBUG trace to:
      backend/test_output/pipeline_trace_real_<YYYYMMDD_HHMMSS>.log

    The log contains every Python log line from src.agent.*, langchain.*,
    langchain_mcp_adapters.*, httpx.* PLUS structured node/state/HITL events
    so the full flow from upload to downloaded CSV is visible in one file.

    On failure the log shows exactly which node failed and why.
    """
    _require_real_infra()

    from src.config import config
    from src.agent.graph import compile_graph

    # --- trace file setup ---
    ts_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    output_dir = Path(__file__).parent.parent / "test_output"
    output_dir.mkdir(exist_ok=True)
    log_path = output_dir / f"pipeline_trace_real_{ts_str}.log"
    log_fh = _setup_trace_logger(log_path)
    tracer = _Tracer(log_fh, log_path)

    bucket = config.bucket_name

    tracer.header(f"REAL-DATA PIPELINE TRACE  {ts_str}")
    tracer.emit("CONFIG", f"bucket={bucket}")
    tracer.emit("CONFIG", f"lambda_mcp_url={config.lambda_mcp_url or '(docker MCP)'}")
    tracer.emit("CONFIG", f"bedrock_model={config.bedrock_model_id}")
    tracer.emit("CONFIG", f"region={config.aws_default_region}")
    tracer.emit("CONFIG", f"excel_file={_EXCEL_PATH}")
    tracer.emit("CONFIG", f"trace_log={log_path}")

    s3 = boto3.client("s3", region_name=config.aws_default_region)

    # --- upload real Excel to S3 ---
    file_size = _EXCEL_PATH.stat().st_size
    tracer.emit("UPLOAD", f"{_EXCEL_FILENAME}  {file_size:,} bytes  -> s3://{bucket}/{_S3_KEY}")
    excel_bytes = _EXCEL_PATH.read_bytes()
    s3.put_object(
        Bucket=bucket,
        Key=_S3_KEY,
        Body=excel_bytes,
        ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    tracer.emit("UPLOAD", "Done.")

    graph = compile_graph(MemorySaver())

    # --- CopilotKit shims (only thing mocked — no browser available) ---
    async def _emit_state(*args, **kwargs):
        state = args[1] if len(args) > 1 else kwargs.get("state", args[0] if args else {})
        if isinstance(state, dict):
            tracer.emit("emit_state", f"phase={state.get('phase', '?')}")

    async def _emit_message(*args, **kwargs):
        msg = args[1] if len(args) > 1 else kwargs.get("message", args[0] if args else "")
        tracer.emit("emit_message", str(msg)[:200])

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

    protocol_mocks: list[tuple[str, Any]] = [
        ("src.agent.nodes.chat.copilotkit_emit_state", emit_state_mock),
        ("src.agent.nodes.ingest.copilotkit_emit_state", emit_state_mock),
        ("src.agent.nodes.ingest.copilotkit_emit_message", emit_msg_mock),
        ("src.agent.nodes.ingest.copilotkit_emit_tool_call", AsyncMock()),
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

    last_node = "START"
    last_state: dict[str, Any] = {}

    tracer.header("PIPELINE STREAM START  (real Bedrock + real MCP)")

    async def _stream_turn(input_state):
        nonlocal last_node, last_state
        try:
            with _apply_patches(protocol_mocks):
                async for chunk in graph.astream(
                    input_state, _THREAD_CONFIG, stream_mode="updates"
                ):
                    for node_name, update in chunk.items():
                        update = update or {}
                        phase = update.get("phase", last_state.get("phase", "?"))
                        elapsed = _elapsed_since_start()
                        tracer.node(node_name, phase, elapsed)
                        tracer.state_delta(update)
                        last_node = node_name
                        last_state = {**last_state, **update}
        except Exception as exc:
            tracer.header("PIPELINE EXCEPTION")
            tracer.emit("FAILURE", f"Last node   : {last_node}")
            tracer.emit("FAILURE", f"Last phase  : {last_state.get('phase', 'unknown')}")
            tracer.emit("FAILURE", f"Exception   : {type(exc).__name__}: {exc}")
            log_fh.flush()
            log_fh.close()
            _cleanup_s3(s3, bucket, _S3_KEY)
            raise

    # Turn 1: upload → ingest → parks at chat_node waiting for user intent
    await _stream_turn(_INITIAL_STATE)

    # Turn 2: user sends extraction intent if graph stopped at plan_ready
    if last_state.get("phase") == "plan_ready":
        tracer.header("PIPELINE STREAM — TURN 2 (extraction intent)")
        from langchain_core.messages import HumanMessage as _HM
        intent_state = {
            **last_state,
            "messages": list(last_state.get("messages", [])) + [_HM(content="Extract all rates")],
        }
        await _stream_turn(intent_state)

    # --- assertions ---
    assert last_state.get("phase") == "exported", (
        f"Pipeline ended in phase='{last_state.get('phase')}' at node='{last_node}'. "
        f"error={last_state.get('error')}\nFull trace: {log_path}"
    )
    assert last_state.get("output_s3_key"), "No output_s3_key in final state"
    assert last_state.get("download_url"), "No download_url in final state"

    # --- download and save CSV locally ---
    output_key = last_state["output_s3_key"]
    csv_bytes = s3.get_object(Bucket=bucket, Key=output_key)["Body"].read()

    output_path = output_dir / "rate_file_real.csv"
    output_path.write_bytes(csv_bytes)

    lines = csv_bytes.decode(errors="replace").splitlines()
    data_rows = len(lines) - 1

    tracer.header("OUTPUT CSV")
    tracer.emit("FILE  ", str(output_path))
    tracer.emit("S3    ", output_key)
    tracer.emit("SIZE  ", f"{len(csv_bytes):,} bytes  |  {data_rows} data rows")
    tracer.emit("HEADER", lines[0] if lines else "(empty)")
    for row in lines[1:4]:
        tracer.emit("ROW   ", row)

    tracer.header(f"COMPLETE  elapsed={_elapsed_since_start()}s")
    tracer.emit("TRACE ", str(log_path))
    tracer.emit("RESULT", "PASS")

    print(f"\nTrace written to: {log_path}")

    log_fh.flush()
    log_fh.close()
    _cleanup_s3(s3, bucket, _S3_KEY)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_START_TIME: float = 0.0


def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3]


def _elapsed_since_start() -> str:
    import time
    global _START_TIME
    if _START_TIME == 0.0:
        _START_TIME = __import__("time").time()
    return f"{__import__('time').time() - _START_TIME:.1f}"


def _cleanup_s3(s3_client, bucket: str, key: str) -> None:
    try:
        s3_client.delete_object(Bucket=bucket, Key=key)
        print(f"\n[CLEANUP] Deleted s3://{bucket}/{key}")
    except Exception as exc:
        print(f"\n[CLEANUP] Warning: could not delete s3://{bucket}/{key}: {exc}")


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
