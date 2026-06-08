"""Structured logging configuration for the Rate Extraction Agent backend.

Call setup_logging() once at app startup. After that every logger in the
codebase will emit JSON lines to stdout AND to Test_logs/{thread_id}/session.jsonl.

Usage
-----
  from src.logging_config import setup_logging, log_context, node_log, step_log
  setup_logging()                        # call once in lifespan / __main__
  log_context.set("abc123")             # set thread_id for current async task
  logger.info("node entered", extra={"phase": "parsing"})
  node_log(logger, "node.enter", "chat_node", thread_id, phase="idle")
  step_log(logger, "chat_node", thread_id, "llm", "bedrock_invoke", duration_ms=320.5)
"""

from __future__ import annotations

import json
import logging
import logging.handlers
import sys
import time
import traceback as _traceback
from contextvars import ContextVar
from pathlib import Path
from typing import Any

# Holds the current session thread_id for the active async task.
# Set this at the start of each agent run so all downstream log lines carry it.
log_context: ContextVar[str] = ContextVar("log_context", default="")

# Project root = two levels above this file: backend/src/ → backend/ → project root
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_TEST_LOGS_DIR = _PROJECT_ROOT / "Test_logs"


class _JSONFormatter(logging.Formatter):
    """Emit one JSON object per log line."""

    def format(self, record: logging.LogRecord) -> str:
        obj: dict[str, Any] = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created))
                + f".{int(record.msecs):03d}Z",
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        thread_id = log_context.get("")
        if thread_id:
            obj["thread_id"] = thread_id
        # Merge any extra fields passed via extra={...}
        skip = {
            "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
            "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
            "created", "msecs", "relativeCreated", "thread", "threadName",
            "processName", "process", "message", "taskName",
        }
        for k, v in record.__dict__.items():
            if k not in skip:
                obj[k] = v
        if record.exc_info:
            obj["exc"] = self.formatException(record.exc_info)
        return json.dumps(obj, default=str)


class SessionFileHandler(logging.Handler):
    """Writes log lines to Test_logs/{thread_id}/session.jsonl.

    Only activates when log_context holds a non-empty thread_id.
    Creates the session directory on first write — no pre-creation needed.
    """

    _formatter = _JSONFormatter()
    _open_files: dict[str, Any] = {}

    def emit(self, record: logging.LogRecord) -> None:
        thread_id = log_context.get("") or getattr(record, "thread_id", "")
        if not thread_id:
            return
        try:
            if thread_id not in self._open_files:
                session_dir = _TEST_LOGS_DIR / thread_id
                session_dir.mkdir(parents=True, exist_ok=True)
                self._open_files[thread_id] = open(
                    session_dir / "session.jsonl", "a", encoding="utf-8"
                )
            line = self._formatter.format(record)
            f = self._open_files[thread_id]
            f.write(line + "\n")
            f.flush()
        except Exception:
            self.handleError(record)


def setup_logging(level: str = "INFO") -> None:
    """Configure root logger to emit JSON to stdout and per-session file. Call once at startup."""
    root = logging.getLogger()
    # Remove any handlers already added (e.g. by uvicorn before lifespan)
    root.handlers.clear()

    stdout_handler = logging.StreamHandler(sys.stdout)
    stdout_handler.setFormatter(_JSONFormatter())
    root.addHandler(stdout_handler)

    file_handler = SessionFileHandler()
    root.addHandler(file_handler)

    root.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Quiet noisy libraries
    for name in ("uvicorn.access", "botocore", "boto3", "urllib3", "httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)

    logging.getLogger(__name__).info("Logging configured", extra={"log_level": level})


# ---------------------------------------------------------------------------
# Structured node lifecycle helpers — used by all agent nodes
# ---------------------------------------------------------------------------


def node_log(
    logger: logging.Logger,
    event: str,
    node: str,
    thread_id: str,
    phase: str = "",
    duration_ms: float | None = None,
    input_summary: list[str] | None = None,
    output_summary: list[str] | None = None,
    error: str | None = None,
) -> None:
    """Emit a structured node lifecycle event (node.enter / node.exit / node.error)."""
    extra: dict[str, Any] = {"event": event, "node": node, "thread_id": thread_id}
    if phase:
        extra["phase"] = phase
    if duration_ms is not None:
        extra["duration_ms"] = round(duration_ms, 1)
    if input_summary is not None:
        extra["input_summary"] = input_summary
    if output_summary is not None:
        extra["output_summary"] = output_summary
    if error is not None:
        extra["error"] = error
    if event == "node.error":
        extra["traceback"] = _traceback.format_exc()
        logger.error(f"{node} {event}", extra=extra)
    else:
        logger.info(f"{node} {event}", extra=extra)


def step_log(
    logger: logging.Logger,
    node: str,
    thread_id: str,
    step_type: str,
    step_name: str,
    duration_ms: float | None = None,
) -> None:
    """Emit an agent.step event for LLM calls, MCP tool calls, and HITL emits."""
    extra: dict[str, Any] = {
        "event": "agent.step",
        "node": node,
        "thread_id": thread_id,
        "step_type": step_type,
        "step_name": step_name,
    }
    if duration_ms is not None:
        extra["duration_ms"] = round(duration_ms, 1)
    logger.info(f"{node} agent.step {step_name}", extra=extra)
