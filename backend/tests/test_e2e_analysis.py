"""
Real-data deep-analysis E2E test.

Runs the full pipeline against real S3, real Bedrock, real Lambda MCP.
Intercepts every LLM call and every MCP tool call at the invoke level
so you can see exactly what went in and what came out.

Output files (written to backend/test_output/):
  pipeline_analysis_<YYYYMMDD_HHMMSS>.md   <- human-readable Markdown analysis
  pipeline_analysis_<YYYYMMDD_HHMMSS>.log  <- raw Python DEBUG logs from all src.* modules

If the pipeline fails, the .md file has a FAILURE section that shows:
  - Which node was active when it failed
  - The exception type and message
  - The full state at time of failure
  - Which MCP call or LLM round was last active

Prerequisites (all loaded automatically from backend/.env):
  - BUCKET_NAME        real S3 bucket
  - LAMBDA_MCP_URL or EXCEL_MCP_URL  MCP endpoint
  - AWS credentials with S3 + Bedrock access

Run:
  cd backend && pytest tests/test_e2e_analysis.py -v -s --timeout=600

The -s flag is essential — prints the node stream in real time.
--timeout=600 allows up to 10 minutes for Bedrock.
"""

from __future__ import annotations

import asyncio
import io
import json
import logging
import os
import textwrap
import traceback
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
# Test data
# ---------------------------------------------------------------------------

_PROJECT_ROOT = Path(__file__).parent.parent.parent
_EXCEL_PATH = _PROJECT_ROOT / "Test data" / "2024 Annuitization Mortality with Improvement.xlsx"
_EXCEL_FILENAME = _EXCEL_PATH.name
_S3_TEST_PREFIX = "e2e-analysis-test"
_S3_KEY = f"{_S3_TEST_PREFIX}/{_EXCEL_FILENAME}"
_THREAD_ID = "analysis-e2e-001"
_THREAD_CONFIG = {"configurable": {"thread_id": _THREAD_ID}}

_INITIAL_STATE: dict[str, Any] = {
    "messages": [HumanMessage(content="start extraction")],
    "s3_keys": [_S3_KEY],
    "phase": "idle",
    "documents": [],
    "plan_correction_count": 0,
}

# ---------------------------------------------------------------------------
# Pre-filled clarification answers for the test run.
# Keys are zero-based question indices ("0", "1", ...).
# Leave empty to simulate the user skipping — the agent will proceed with
# its best guess, but rate_id and other user-required fields will be blank.
#
# Example (fill these in before running):
#   _CLARIFICATION_ANSWERS = {
#       "0": "IA2027M",          # Rate ID for Male rows
#       "1": "IA",               # Rate Type segment code
#       "2": "2027",             # Target issue year
#       "3": "Use Qx Table",     # Which source sheet to use
#   }
# ---------------------------------------------------------------------------
_CLARIFICATION_ANSWERS: dict[str, str] = {
    "0": "2027IA",         # Rate ID
    "1": "PM",             # Rate Type segment code
    "2": "2027",           # Target issue year
    "3": "Use Qx Table",   # Which source sheet to use
}


# ---------------------------------------------------------------------------
# Skip guard
# ---------------------------------------------------------------------------


def _require_real_infra():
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
# Event recorder — collects every intercepted call
# ---------------------------------------------------------------------------


class _EventRecorder:
    """Thread-safe append-only list of pipeline events."""

    def __init__(self):
        self._events: list[dict] = []

    def add(self, kind: str, **fields):
        self._events.append({
            "ts": _ts(),
            "kind": kind,
            **fields,
        })

    def all(self) -> list[dict]:
        return list(self._events)

    def by_kind(self, kind: str) -> list[dict]:
        return [e for e in self._events if e["kind"] == kind]


_rec = _EventRecorder()


def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3]


# ---------------------------------------------------------------------------
# MCP tool call interceptor
# ---------------------------------------------------------------------------

_ORIGINAL_AINVOKE: dict[str, Any] = {}


def _patch_base_tool_ainvoke(recorder: _EventRecorder):
    """
    Patch BaseTool.ainvoke on the base class so every tool call is recorded
    without modifying individual tool objects (which are Pydantic models and
    reject attribute assignment).
    """
    from langchain_core.tools import BaseTool
    original = BaseTool.ainvoke

    async def _traced_ainvoke(self, input_val, *args, **kwargs):
        recorder.add("mcp_call", tool=self.name, input=_safe_json(input_val))
        try:
            result = await original(self, input_val, *args, **kwargs)
            recorder.add("mcp_result", tool=self.name, output=_safe_json(result), ok=True)
            return result
        except Exception as exc:
            recorder.add("mcp_result", tool=self.name, output=str(exc), ok=False)
            raise

    BaseTool.ainvoke = _traced_ainvoke
    return BaseTool, original


def _restore_base_tool_ainvoke(cls, original):
    cls.ainvoke = original


def _patch_get_tools(recorder: _EventRecorder):
    """Record which tools were loaded from MCP (without wrapping them)."""
    from langchain_mcp_adapters.client import MultiServerMCPClient
    original_get_tools = MultiServerMCPClient.get_tools

    async def _patched_get_tools(self, *args, **kwargs):
        tools = await original_get_tools(self, *args, **kwargs)
        recorder.add("mcp_tools_loaded", tools=[t.name for t in tools])
        return tools  # return real tools unmodified

    MultiServerMCPClient.get_tools = _patched_get_tools
    return original_get_tools


def _restore_get_tools(original):
    from langchain_mcp_adapters.client import MultiServerMCPClient
    MultiServerMCPClient.get_tools = original


# ---------------------------------------------------------------------------
# LLM call interceptor
# ---------------------------------------------------------------------------


def _patch_bedrock(recorder: _EventRecorder):
    """
    Monkey-patch ChatBedrockConverse._generate so every LLM call
    (prompt messages + raw response) is recorded.
    """
    try:
        from langchain_aws import ChatBedrockConverse
    except ImportError:
        return None, None

    original_generate = ChatBedrockConverse._generate

    def _patched_generate(self, messages, stop=None, run_manager=None, **kwargs):
        # Record prompt (truncate to avoid enormous logs)
        prompt_summary = []
        for m in messages:
            role = getattr(m, "type", type(m).__name__)
            content = m.content if isinstance(m.content, str) else json.dumps(m.content, default=str)
            prompt_summary.append({"role": role, "chars": len(content), "preview": content[:400]})
        recorder.add("llm_request", model=getattr(self, "model_id", "?"), messages=prompt_summary)

        result = original_generate(self, messages, stop=stop, run_manager=run_manager, **kwargs)

        # Record response
        gen = result.generations[0] if result.generations else None
        if gen:
            text = gen.text if hasattr(gen, "text") else str(gen)
            tool_calls = []
            if hasattr(gen, "message") and hasattr(gen.message, "tool_calls"):
                tool_calls = [
                    {"name": tc.get("name", "?"), "args_preview": str(tc.get("args", {}))[:200]}
                    for tc in (gen.message.tool_calls or [])
                ]
            recorder.add(
                "llm_response",
                chars=len(text),
                preview=text[:600],
                tool_calls=tool_calls,
            )

        return result

    ChatBedrockConverse._generate = _patched_generate
    return ChatBedrockConverse, original_generate


def _restore_bedrock(cls, original):
    if cls is not None:
        cls._generate = original


# ---------------------------------------------------------------------------
# Markdown report writer
# ---------------------------------------------------------------------------


class _MarkdownReport:
    def __init__(self, path: Path):
        self._path = path
        self._buf = io.StringIO()
        path.parent.mkdir(exist_ok=True)

    def _w(self, line: str = ""):
        self._buf.write(line + "\n")

    def write_header(self, excel_file: str, s3_key: str, bucket: str, mcp_url: str, model: str):
        self._w(f"# Pipeline Analysis Report")
        self._w()
        self._w(f"**Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")
        self._w(f"**Input file:** `{excel_file}`")
        self._w(f"**S3 key:** `s3://{bucket}/{s3_key}`")
        self._w(f"**MCP endpoint:** `{mcp_url}`")
        self._w(f"**LLM model:** `{model}`")
        self._w()
        self._w("---")
        self._w()

    def write_pipeline_overview(self, nodes: list[dict]):
        self._w("## Pipeline Flow")
        self._w()
        self._w("| # | Node | Phase In | Phase Out | Duration |")
        self._w("|---|------|----------|-----------|----------|")
        for i, n in enumerate(nodes, 1):
            self._w(f"| {i} | `{n['name']}` | `{n['phase_in']}` | `{n['phase_out']}` | {n['duration_ms']}ms |")
        self._w()

    def write_node_section(self, node_name: str, phase: str, state_delta: dict,
                           events_before: list[dict], events_during: list[dict]):
        self._w(f"---")
        self._w()
        self._w(f"## Node: `{node_name}`")
        self._w()
        self._w(f"**Phase on exit:** `{phase}`")
        self._w()

        # State delta
        self._w("### State Output")
        self._w()
        self._w("```json")
        self._w(_safe_json(state_delta, indent=2))
        self._w("```")
        self._w()

        # MCP calls during this node
        mcp_calls = [e for e in events_during if e["kind"] in ("mcp_call", "mcp_result")]
        if mcp_calls:
            self._w("### MCP Tool Calls")
            self._w()
            i = 0
            while i < len(mcp_calls):
                e = mcp_calls[i]
                if e["kind"] == "mcp_call":
                    result_e = mcp_calls[i + 1] if i + 1 < len(mcp_calls) and mcp_calls[i + 1]["kind"] == "mcp_result" else None
                    self._w(f"#### `{e['tool']}` — {e['ts']}")
                    self._w()
                    self._w("**Input:**")
                    self._w("```json")
                    self._w(e["input"])
                    self._w("```")
                    if result_e:
                        status = "OK" if result_e["ok"] else "ERROR"
                        self._w(f"**Output ({status}):**")
                        self._w("```")
                        output_text = result_e["output"]
                        # Truncate very long outputs but keep the shape visible
                        if len(output_text) > 2000:
                            output_text = output_text[:2000] + f"\n... [{len(result_e['output']) - 2000} chars truncated]"
                        self._w(output_text)
                        self._w("```")
                        i += 2
                    else:
                        i += 1
                    self._w()
                else:
                    i += 1

        # LLM calls during this node
        llm_events = [e for e in events_during if e["kind"] in ("llm_request", "llm_response")]
        if llm_events:
            self._w("### LLM Calls")
            self._w()
            round_num = 0
            i = 0
            while i < len(llm_events):
                e = llm_events[i]
                if e["kind"] == "llm_request":
                    round_num += 1
                    resp_e = llm_events[i + 1] if i + 1 < len(llm_events) and llm_events[i + 1]["kind"] == "llm_response" else None
                    self._w(f"#### Round {round_num} — {e['ts']}")
                    self._w()
                    self._w(f"**Model:** `{e['model']}`  |  **Messages sent:** {len(e['messages'])}")
                    self._w()
                    for m in e["messages"]:
                        self._w(f"- `{m['role']}` ({m['chars']} chars)")
                        if m["preview"].strip():
                            preview = textwrap.indent(m["preview"][:300], "  > ")
                            self._w(preview)
                    self._w()
                    if resp_e:
                        self._w(f"**Response:** {resp_e['chars']} chars")
                        if resp_e["tool_calls"]:
                            self._w()
                            self._w("**Tool calls requested:**")
                            for tc in resp_e["tool_calls"]:
                                self._w(f"- `{tc['name']}` — {tc['args_preview']}")
                        if resp_e["preview"].strip():
                            self._w()
                            self._w("**Response preview:**")
                            self._w("```")
                            self._w(resp_e["preview"][:600])
                            self._w("```")
                        i += 2
                    else:
                        i += 1
                    self._w()
                else:
                    i += 1

    def write_hitl_section(self, action: str, response: str, ts: str):
        self._w(f"### HITL: `{action}`")
        self._w()
        self._w(f"- **Time:** {ts}")
        self._w(f"- **Auto-response:** `{response}`")
        self._w()

    def write_failure(self, last_node: str, last_phase: str, exc: Exception, last_state: dict):
        self._w("---")
        self._w()
        self._w("## FAILURE")
        self._w()
        self._w(f"> **Pipeline failed at node `{last_node}` in phase `{last_phase}`**")
        self._w()
        self._w(f"**Exception:** `{type(exc).__name__}: {exc}`")
        self._w()
        self._w("**Traceback:**")
        self._w("```")
        self._w(traceback.format_exc())
        self._w("```")
        self._w()
        self._w("**State at failure:**")
        self._w("```json")
        safe_state = {k: v for k, v in last_state.items() if k != "messages"}
        self._w(_safe_json(safe_state, indent=2))
        self._w("```")
        self._w()

    def write_success(self, csv_path: Path, output_key: str, csv_bytes: bytes):
        self._w("---")
        self._w()
        self._w("## Result: PASS")
        self._w()
        self._w(f"**Output CSV:** `{csv_path}`")
        self._w(f"**S3 key:** `{output_key}`")
        self._w(f"**Size:** {len(csv_bytes):,} bytes")
        self._w()
        lines = csv_bytes.decode(errors="replace").splitlines()
        data_rows = len(lines) - 1
        self._w(f"**Data rows:** {data_rows}")
        self._w()
        self._w("**CSV preview (header + first 5 rows):**")
        self._w("```csv")
        for line in lines[:6]:
            self._w(line)
        self._w("```")
        self._w()

    def write_mcp_summary(self, events: list[dict]):
        calls = [e for e in events if e["kind"] == "mcp_call"]
        if not calls:
            return
        self._w("---")
        self._w()
        self._w("## MCP Call Summary")
        self._w()
        from collections import Counter
        counts = Counter(e["tool"] for e in calls)
        self._w("| Tool | Calls |")
        self._w("|------|-------|")
        for tool, count in sorted(counts.items()):
            self._w(f"| `{tool}` | {count} |")
        self._w()

    def write_llm_summary(self, events: list[dict]):
        llm_reqs = [e for e in events if e["kind"] == "llm_request"]
        llm_resps = [e for e in events if e["kind"] == "llm_response"]
        if not llm_reqs:
            return
        self._w("---")
        self._w()
        self._w("## LLM Call Summary")
        self._w()
        self._w(f"**Total LLM rounds:** {len(llm_reqs)}")
        total_tool_calls = sum(len(e.get("tool_calls", [])) for e in llm_resps)
        self._w(f"**Total tool calls requested by LLM:** {total_tool_calls}")
        self._w()

    def flush(self):
        content = self._buf.getvalue()
        self._path.write_text(content, encoding="utf-8")
        return self._path


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _safe_json(obj: Any, indent: int | None = None) -> str:
    try:
        return json.dumps(obj, indent=indent, default=str, ensure_ascii=False)
    except Exception:
        return str(obj)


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


def _cleanup_s3(s3_client, bucket: str, key: str) -> None:
    try:
        s3_client.delete_object(Bucket=bucket, Key=key)
        print(f"\n[CLEANUP] Deleted s3://{bucket}/{key}")
    except Exception as exc:
        print(f"\n[CLEANUP] Warning: could not delete s3://{bucket}/{key}: {exc}")


# ---------------------------------------------------------------------------
# Main test
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_real_data_e2e_with_analysis():
    """
    Full real-infra pipeline with deep call analysis.

    Every MCP tool call and LLM round is intercepted and written
    to backend/test_output/pipeline_analysis_<timestamp>.md.
    """
    _require_real_infra()

    from src.config import config as app_config
    from src.agent.graph import compile_graph

    output_dir = Path(__file__).parent.parent / "test_output"
    output_dir.mkdir(exist_ok=True)
    ts_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    md_path = output_dir / f"pipeline_analysis_{ts_str}.md"
    log_path = output_dir / f"pipeline_analysis_{ts_str}.log"

    # --- wire Python logging -> file ---
    log_fh = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    log_fh.setLevel(logging.DEBUG)
    log_fh.setFormatter(logging.Formatter(
        "%(asctime)s.%(msecs)03d  %(levelname)-8s  %(name)-45s  %(message)s",
        datefmt="%H:%M:%S",
    ))
    logging.getLogger().addHandler(log_fh)
    for ns in ["src.agent", "src.cir", "src.validation", "src.provenance",
               "src.config", "src.db", "langchain", "langchain_mcp_adapters"]:
        logging.getLogger(ns).setLevel(logging.DEBUG)

    recorder = _EventRecorder()
    report = _MarkdownReport(md_path)

    bucket = app_config.bucket_name
    mcp_url = app_config.lambda_mcp_url or app_config.excel_mcp_url or "(docker)"
    model_id = app_config.bedrock_model_id

    report.write_header(_EXCEL_FILENAME, _S3_KEY, bucket, mcp_url, model_id)

    print(f"\n[CONFIG] bucket       : {bucket}")
    print(f"[CONFIG] mcp_url      : {mcp_url}")
    print(f"[CONFIG] model        : {model_id}")
    print(f"[CONFIG] excel_file   : {_EXCEL_PATH}")
    print(f"[OUTPUT] report       : {md_path}")
    print(f"[OUTPUT] log          : {log_path}")

    s3 = boto3.client("s3", region_name=app_config.aws_default_region)

    # Upload real Excel to S3
    print(f"\n[UPLOAD] {_EXCEL_FILENAME} ({_EXCEL_PATH.stat().st_size:,} bytes) -> s3://{bucket}/{_S3_KEY}")
    s3.put_object(
        Bucket=bucket, Key=_S3_KEY, Body=_EXCEL_PATH.read_bytes(),
        ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    graph = compile_graph(MemorySaver())

    # --- Intercept MCP tool calls, tool list loading, and LLM ---
    original_get_tools = _patch_get_tools(recorder)
    base_tool_cls, original_ainvoke = _patch_base_tool_ainvoke(recorder)
    bedrock_cls, original_generate = _patch_bedrock(recorder)

    # --- CopilotKit shims ---
    hitl_events: list[dict] = []

    async def _emit_state(*args, **kwargs):
        state = args[1] if len(args) > 1 else kwargs.get("state", args[0] if args else {})
        if isinstance(state, dict):
            phase = state.get("phase", "?")
            recorder.add("emit_state", phase=phase)
            print(f"  [EMIT_STATE] phase={phase}")

    async def _emit_message(*args, **kwargs):
        msg = args[1] if len(args) > 1 else kwargs.get("message", args[0] if args else "")
        recorder.add("emit_message", text=str(msg)[:300])
        print(f"  [EMIT_MSG] {str(msg)[:120]}")

    def _auto_interrupt(action: str = "", args: dict = None, **_):
        if action == "confirmExtractionPlan":
            resp = '{"action": "confirmed"}'
        elif action == "approveAndExport":
            resp = '{"action": "approved"}'
        elif action == "clarifyQuestions":
            # Print questions so they're visible in test output
            questions = (args or {}).get("questions", [])
            if questions:
                print(f"\n  [HITL] clarifyQuestions — {len(questions)} question(s):")
                for i, q in enumerate(questions):
                    print(f"    [{i}] {q}")
                print(f"  [HITL] Answering with _CLARIFICATION_ANSWERS = {_CLARIFICATION_ANSWERS}")
            if _CLARIFICATION_ANSWERS:
                resp = json.dumps({"answers": _CLARIFICATION_ANSWERS})
            else:
                resp = '{"answers": {}}'
        else:
            resp = '{"action": "confirmed"}'
        recorder.add("hitl", action=action, response=resp)
        hitl_events.append({"action": action, "response": resp, "ts": _ts()})
        print(f"  [HITL] action={action} -> {resp}")
        return (resp, [])

    protocol_mocks = [
        ("src.agent.nodes.chat.copilotkit_emit_state", AsyncMock(side_effect=_emit_state)),
        ("src.agent.nodes.ingest.copilotkit_emit_state", AsyncMock(side_effect=_emit_state)),
        ("src.agent.nodes.ingest.copilotkit_emit_message", AsyncMock(side_effect=_emit_message)),
        ("src.agent.nodes.ingest.copilotkit_emit_tool_call", AsyncMock()),
        ("src.agent.nodes.plan.copilotkit_emit_state", AsyncMock(side_effect=_emit_state)),
        ("src.agent.nodes.plan.copilotkit_emit_message", AsyncMock(side_effect=_emit_message)),
        ("src.agent.nodes.extract.copilotkit_emit_state", AsyncMock(side_effect=_emit_state)),
        ("src.agent.nodes.extract.copilotkit_emit_tool_call", AsyncMock()),
        ("src.agent.nodes.export.copilotkit_emit_state", AsyncMock(side_effect=_emit_state)),
        ("src.agent.nodes.export.copilotkit_emit_message", AsyncMock(side_effect=_emit_message)),
        ("src.agent.nodes.plan.copilotkit_interrupt", MagicMock(side_effect=_auto_interrupt)),
        ("src.agent.nodes.export.copilotkit_interrupt", MagicMock(side_effect=_auto_interrupt)),
        ("src.agent.nodes.plan.capture_experience", AsyncMock()),
        ("src.agent.nodes.plan.upsert_user_preferences", AsyncMock()),
        ("src.agent.nodes.export.fire_background_reviewers", MagicMock()),
        ("src.agent.nodes.plan.fire_background_reviewers", MagicMock()),
    ]

    # -----------------------------------------------------------------------
    # Stream pipeline
    # -----------------------------------------------------------------------
    last_node = "START"
    last_state: dict[str, Any] = {}
    exc_caught: Exception | None = None
    node_timeline: list[dict] = []  # for the overview table
    event_cursor = 0  # index into recorder.all() at start of each node

    print(f"\n{'=' * 60}")
    print("STARTING PIPELINE  (real Bedrock + real MCP)")
    print(f"{'=' * 60}")

    async def _stream_turn(input_state):
        nonlocal last_node, last_state, exc_caught, event_cursor
        try:
            with _apply_patches(protocol_mocks):
                async for chunk in graph.astream(
                    input_state, _THREAD_CONFIG, stream_mode="updates"
                ):
                    for node_name, update in chunk.items():
                        update = update or {}
                        phase_in = last_state.get("phase", "idle")
                        phase_out = update.get("phase", phase_in)
                        ts_start = _ts()

                        print(f"\n{'=' * 60}")
                        print(f"[{ts_start}] NODE: {node_name:<38}  phase={phase_out}")
                        if update.get("error"):
                            print(f"  [ERROR] {update['error']}")

                        # Capture events that fired since last node boundary
                        all_events = recorder.all()
                        events_during = all_events[event_cursor:]
                        event_cursor = len(all_events)

                        node_timeline.append({
                            "name": node_name,
                            "phase_in": phase_in,
                            "phase_out": phase_out,
                            "duration_ms": "—",
                        })

                        for hitl_e in [e for e in events_during if e["kind"] == "hitl"]:
                            report.write_hitl_section(hitl_e["action"], hitl_e["response"], hitl_e["ts"])

                        report.write_node_section(
                            node_name, phase_out, update,
                            events_before=[], events_during=events_during,
                        )

                        last_node = node_name
                        last_state = {**last_state, **update}
        except Exception as exc:
            exc_caught = exc
            print(f"\n{'!' * 60}")
            print(f"[FAILURE] Last node  : {last_node}")
            print(f"[FAILURE] Last phase : {last_state.get('phase', 'unknown')}")
            print(f"[FAILURE] Exception  : {type(exc).__name__}: {exc}")
            print(f"{'!' * 60}")

    # Turn 1: upload → ingest → parks at chat_node waiting for user intent
    await _stream_turn(_INITIAL_STATE)

    # Turn 2: user sends extraction intent if graph stopped at plan_ready
    if not exc_caught and last_state.get("phase") == "plan_ready":
        print(f"\n{'=' * 60}")
        print("TURN 2 — extraction intent")
        print(f"{'=' * 60}")
        from langchain_core.messages import HumanMessage as _HM
        intent_state = {
            **last_state,
            "messages": list(last_state.get("messages", [])) + [_HM(content="Extract all rates")],
        }
        await _stream_turn(intent_state)

    # Restore monkey-patches
    _restore_get_tools(original_get_tools)
    _restore_base_tool_ainvoke(base_tool_cls, original_ainvoke)
    _restore_bedrock(bedrock_cls, original_generate)

    # -----------------------------------------------------------------------
    # Write report
    # -----------------------------------------------------------------------
    all_events = recorder.all()

    # Insert pipeline overview now that we have the full timeline
    # (prepend into buffer by rebuilding — simpler than seeking)
    overview_buf = io.StringIO()
    overview_buf.write("## Pipeline Flow\n\n")
    overview_buf.write("| # | Node | Phase In | Phase Out |\n")
    overview_buf.write("|---|------|-----------|-----------|\n")
    for i, n in enumerate(node_timeline, 1):
        overview_buf.write(f"| {i} | `{n['name']}` | `{n['phase_in']}` | `{n['phase_out']}` |\n")
    overview_buf.write("\n")

    report._buf = io.StringIO(
        # Re-insert overview after the header (after "---\n")
        report._buf.getvalue().replace("---\n\n", "---\n\n" + overview_buf.getvalue(), 1)
    )
    report._buf.seek(0, 2)  # seek to end

    report.write_mcp_summary(all_events)
    report.write_llm_summary(all_events)

    if exc_caught:
        report.write_failure(last_node, last_state.get("phase", "?"), exc_caught, last_state)

    # CSV output
    if last_state.get("output_s3_key"):
        output_key = last_state["output_s3_key"]
        csv_bytes = s3.get_object(Bucket=bucket, Key=output_key)["Body"].read()
        csv_path = output_dir / f"rate_file_analysis_{ts_str}.csv"
        csv_path.write_bytes(csv_bytes)
        report.write_success(csv_path, output_key, csv_bytes)
        print(f"\n[OUTPUT] CSV saved -> {csv_path}")

    md_file = report.flush()
    log_fh.flush()
    log_fh.close()
    logging.getLogger().removeHandler(log_fh)

    print(f"\n[OUTPUT] Analysis report -> {md_file}")
    print(f"[OUTPUT] Debug log       -> {log_path}")

    _cleanup_s3(s3, bucket, _S3_KEY)

    # -----------------------------------------------------------------------
    # Assertions
    # -----------------------------------------------------------------------
    if exc_caught:
        pytest.fail(
            f"Pipeline raised {type(exc_caught).__name__}: {exc_caught}\n"
            f"Analysis report: {md_file}"
        )

    assert last_state.get("phase") == "exported", (
        f"Pipeline ended in phase='{last_state.get('phase')}' at node='{last_node}'. "
        f"error={last_state.get('error')}\nAnalysis report: {md_file}"
    )

    # Validate output CSV shape and content
    if last_state.get("output_s3_key"):
        import csv
        import io as _io

        output_key = last_state["output_s3_key"]
        csv_bytes = s3.get_object(Bucket=bucket, Key=output_key)["Body"].read()
        reader = csv.DictReader(_io.StringIO(csv_bytes.decode(errors="replace")))
        rows = list(reader)

        # --- Data-driven assertions: derive everything from the CSV itself ---
        # No hardcoded rate_ids, ages, or duration counts.

        assert len(rows) > 0, f"Output CSV is empty. Analysis report: {md_file}"

        # Column name normalisation (CSV may use lowercase or title case)
        def _col(row, *names):
            for n in names:
                if n in row:
                    return row[n]
            return None

        # 1. Must have both genders
        genders = {_col(r, "gender", "Gender") for r in rows}
        genders.discard(None)
        assert len(genders) == 2, (
            f"Expected exactly 2 genders, got {genders}. Analysis report: {md_file}"
        )

        # 2. Both genders must have roughly equal row counts (symmetric extraction)
        gender_counts = {}
        for r in rows:
            g = _col(r, "gender", "Gender")
            gender_counts[g] = gender_counts.get(g, 0) + 1
        counts = list(gender_counts.values())
        assert abs(counts[0] - counts[1]) <= 10, (
            f"Gender row counts should be equal, got {gender_counts}. "
            f"Analysis report: {md_file}"
        )

        # 3. All rates must be valid mortality probabilities (0 <= rate <= 1)
        # rate=0.0 is valid for the upper triangle (attained age beyond base table)
        bad_rates = [r for r in rows if not (0.0 <= float(_col(r, "rate", "Rate") or 0) <= 1.0)]
        assert len(bad_rates) == 0, (
            f"{len(bad_rates)} rows have invalid rates (must be in [0, 1]). "
            f"First bad: {bad_rates[0]}. Analysis report: {md_file}"
        )

        # 4. Ages must be a contiguous range starting at the same minimum for both genders
        ages = sorted({int(_col(r, "age", "Age")) for r in rows})
        assert len(ages) >= 2, f"Expected multiple distinct ages, got {ages}"
        assert ages == list(range(ages[0], ages[-1] + 1)), (
            f"Age range has gaps: {ages[:5]}...{ages[-5:]}. Analysis report: {md_file}"
        )

        # 5. Durations must be a contiguous range starting at 1
        durations = sorted({int(_col(r, "duration", "Duration")) for r in rows})
        assert durations[0] == 1, (
            f"Durations must start at 1, got min={durations[0]}. Analysis report: {md_file}"
        )
        assert durations == list(range(1, durations[-1] + 1)), (
            f"Duration range has gaps. Analysis report: {md_file}"
        )

        # 6. Rate ID must be non-empty and consistent (user-provided, not validated for value)
        rate_ids = {_col(r, "rate_id", "Rate ID", "rate ID") for r in rows}
        rate_ids.discard(None)
        rate_ids.discard("")
        assert len(rate_ids) >= 1, (
            f"rate_id column is empty or missing. Analysis report: {md_file}"
        )

        # 7. Full matrix: all age×duration combinations present for both genders
        # (upper triangle has rate=0.0, lower triangle has real rates)
        n_ages = len(ages)
        n_durations = len(durations)
        expected_rows = n_ages * n_durations * len(genders)
        assert len(rows) == expected_rows, (
            f"Expected {expected_rows} rows ({n_ages} ages × {n_durations} durations × {len(genders)} genders), "
            f"got {len(rows)}. Analysis report: {md_file}"
        )

        print(f"\n[ASSERT] rows={len(rows)}, genders={gender_counts}, "
              f"ages={ages[0]}-{ages[-1]}, durations=1-{durations[-1]}, "
              f"rate_ids={rate_ids}")
