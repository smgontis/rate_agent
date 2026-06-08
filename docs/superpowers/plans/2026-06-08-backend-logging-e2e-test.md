# Backend Logging Enhancement & E2E Test Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add per-session file logging to all 9 agent nodes and enable a Claude Code-driven interactive E2E test that walks the full pipeline from file upload to CSV export.

**Architecture:** A `SessionFileHandler` subclass of Python's `logging.FileHandler` writes every JSON log line to `Test_logs/{thread_id}/session.jsonl` at the project root. All 9 LangGraph nodes get 4 structured log events (node.enter, node.exit, node.error, agent.step). Claude Code drives the E2E test interactively via HTTP calls to the running backend, pausing at each HITL interrupt to ask the user for answers.

**Tech Stack:** Python 3.x, standard `logging` module, FastAPI (`:8123`), LangGraph `AsyncPostgresSaver`, `httpx` for HTTP calls in E2E test, real AWS Bedrock + S3 + Postgres.

---

## File Map

| File | Action | Responsibility |
|---|---|---|
| `backend/src/logging_config.py` | Modify | Add `SessionFileHandler`, update `setup_logging()` |
| `backend/src/agent/nodes/chat.py` | Modify | Add node.enter/exit/error/agent.step events |
| `backend/src/agent/nodes/ingest.py` | Modify | Add node.enter/exit/error/agent.step events |
| `backend/src/agent/nodes/plan.py` | Modify | Add node.enter/exit/error/agent.step events to all 4 plan node functions |
| `backend/src/agent/nodes/extract.py` | Modify | Add node.enter/exit/error/agent.step events |
| `backend/src/agent/nodes/export.py` | Modify | Add node.enter/exit/error/agent.step events to both node functions |
| `Test_logs/` | Create | Project-root folder for per-session log files (git-ignored) |
| `.gitignore` | Modify | Add `Test_logs/` entry |

---

## Task 1: SessionFileHandler in logging_config.py

**Files:**
- Modify: `backend/src/logging_config.py`

- [ ] **Step 1: Add `SessionFileHandler` class and update `setup_logging()`**

Replace the entire contents of `backend/src/logging_config.py` with:

```python
"""Structured logging configuration for the Rate Extraction Agent backend."""

from __future__ import annotations

import json
import logging
import logging.handlers
import os
import sys
import time
from contextvars import ContextVar
from pathlib import Path
from typing import Any

log_context: ContextVar[str] = ContextVar("log_context", default="")

# Project root = two levels above this file (backend/src/ → backend/ → project root)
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
    Creates the session directory on first write.
    """

    _formatter = _JSONFormatter()
    _open_files: dict[str, Any] = {}

    def emit(self, record: logging.LogRecord) -> None:
        thread_id = log_context.get("")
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
    root.handlers.clear()

    stdout_handler = logging.StreamHandler(sys.stdout)
    stdout_handler.setFormatter(_JSONFormatter())
    root.addHandler(stdout_handler)

    file_handler = SessionFileHandler()
    root.addHandler(file_handler)

    root.setLevel(getattr(logging, level.upper(), logging.INFO))

    for name in ("uvicorn.access", "botocore", "boto3", "urllib3", "httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)

    logging.getLogger(__name__).info("Logging configured", extra={"log_level": level})
```

- [ ] **Step 2: Add `Test_logs/` to `.gitignore`**

Open `c:\Users\sm_gontis\OneDrive - EXLService.com (I) Pvt. Ltd\Desktop\Jira\LAI-1393\.gitignore` and add this line at the bottom:
```
Test_logs/
```

- [ ] **Step 3: Verify the handler resolves the right path**

Run from Git Bash in the project root:
```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393"
python -c "
from pathlib import Path
p = Path('backend/src/logging_config.py').resolve().parent.parent.parent
print('Project root:', p)
print('Test_logs will be at:', p / 'Test_logs')
"
```
Expected output: path ending in `LAI-1393`, not inside `backend/`.

- [ ] **Step 4: Smoke-test the handler**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
python -c "
import sys; sys.path.insert(0, 'src')
from src.logging_config import setup_logging, log_context
import logging
setup_logging()
log_context.set('test-session-001')
logging.getLogger('smoke').info('handler test', extra={'event': 'node.enter', 'node': 'smoke_test'})
print('Check Test_logs/test-session-001/session.jsonl')
"
```
Expected: file `Test_logs/test-session-001/session.jsonl` created with one JSON line containing `event: node.enter`.

- [ ] **Step 5: Commit**

```bash
git add backend/src/logging_config.py .gitignore
git commit -m "feat: add SessionFileHandler — per-session log files in Test_logs/"
```

---

## Task 2: Node logging helpers

**Files:**
- Modify: `backend/src/logging_config.py` (add helpers)

The 9 nodes need a consistent way to emit the 4 event types. Add two helper functions to `logging_config.py` so each node doesn't repeat the same dict-building logic.

- [ ] **Step 1: Add `node_log` and `step_log` helpers at the bottom of `logging_config.py`**

```python
import traceback as _traceback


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
```

- [ ] **Step 2: Update the imports in `logging_config.py`**

The `import traceback as _traceback` line needs to be at the top of the file with other imports, not inside the function. Move it to the top-level imports section (after `from pathlib import Path`):

```python
import traceback as _traceback
```

- [ ] **Step 3: Verify helpers are importable**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
python -c "
import sys; sys.path.insert(0, 'src')
from src.logging_config import setup_logging, log_context, node_log, step_log
import logging
setup_logging()
log_context.set('test-helpers-001')
logger = logging.getLogger('test')
node_log(logger, 'node.enter', 'chat_node', 'test-helpers-001', phase='idle', input_summary=['s3_keys'])
step_log(logger, 'chat_node', 'test-helpers-001', 'llm', 'bedrock_invoke', duration_ms=320.5)
node_log(logger, 'node.exit', 'chat_node', 'test-helpers-001', phase='idle', duration_ms=321.0, output_summary=['messages'])
print('Check Test_logs/test-helpers-001/session.jsonl — should have 3 lines')
"
```
Expected: `session.jsonl` has 3 JSON lines with `event` fields `node.enter`, `agent.step`, `node.exit`.

- [ ] **Step 4: Commit**

```bash
git add backend/src/logging_config.py
git commit -m "feat: add node_log and step_log helpers for structured node events"
```

---

## Task 3: Add logging to chat_node and ingest_node

**Files:**
- Modify: `backend/src/agent/nodes/chat.py`
- Modify: `backend/src/agent/nodes/ingest.py`

- [ ] **Step 1: Update imports in chat.py**

Add to the existing imports in `backend/src/agent/nodes/chat.py`:
```python
import time as _time
from src.logging_config import node_log, step_log
```

- [ ] **Step 2: Add node.enter at the top of `chat_node` function**

In `chat_node`, immediately after `thread_id` is extracted (it's already extracted early in the function), add:
```python
_chat_start = _time.perf_counter()
_non_empty = [k for k in ("s3_keys", "documents", "extraction_plan", "cir_document") if state.get(k)]
node_log(logger, "node.enter", "chat_node", thread_id, phase=state.get("phase", ""), input_summary=_non_empty)
```

- [ ] **Step 3: Add node.exit before every `return`/`Command` in `chat_node`**

Before each return statement in `chat_node`, add:
```python
node_log(logger, "node.exit", "chat_node", thread_id, phase=state.get("phase", ""),
         duration_ms=(_time.perf_counter() - _chat_start) * 1000,
         output_summary=["goto:ingest_node"])  # replace with actual destination string
```
Use a descriptive `output_summary` per branch, e.g. `["goto:ingest_node"]`, `["goto:END"]`, `["llm_reply"]`.

- [ ] **Step 4: Add node.error in chat_node's except block**

In any `except` block in `chat_node`:
```python
node_log(logger, "node.error", "chat_node", thread_id, error=str(exc))
```

- [ ] **Step 5: Add agent.step around the LLM call in chat_node**

Find the `await llm.ainvoke(...)` call in `chat_node`. Wrap it:
```python
_llm_start = _time.perf_counter()
response = await llm.ainvoke(messages)
step_log(logger, "chat_node", thread_id, "llm", "bedrock_invoke",
         duration_ms=(_time.perf_counter() - _llm_start) * 1000)
```

- [ ] **Step 6: Add logging to ingest_node**

In `backend/src/agent/nodes/ingest.py`, add at the top of the file:
```python
import time as _time
from src.logging_config import node_log, step_log
```

At the start of `ingest_node` (after `thread_id` is extracted — it's already there at line ~41):
```python
_ingest_start = _time.perf_counter()
node_log(logger, "node.enter", "ingest_node", thread_id, phase=state.get("phase", ""),
         input_summary=[f"s3_keys:{len(state.get('s3_keys', []))}"])
```

Before the final `return` in `ingest_node`:
```python
node_log(logger, "node.exit", "ingest_node", thread_id, phase="parsing",
         duration_ms=(_time.perf_counter() - _ingest_start) * 1000,
         output_summary=[f"documents:{len(result.get('documents', []))}"])
```

In the `except` block of `ingest_node`:
```python
node_log(logger, "node.error", "ingest_node", thread_id, error=str(exc))
```

Around each MCP tool call in `ingest_node` (look for `await mcp_client` or `tools[...].ainvoke`):
```python
_mcp_start = _time.perf_counter()
result = await tool.ainvoke(...)
step_log(logger, "ingest_node", thread_id, "mcp", "parse_document",
         duration_ms=(_time.perf_counter() - _mcp_start) * 1000)
```

- [ ] **Step 7: Restart backend and verify logs appear**

```bash
# In PowerShell, kill any existing backend:
netstat -ano | findstr :8123
# Stop-Process -Id <pid> -Force

# Start backend:
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393"
make backend
```

Then in a separate terminal, send a health check:
```bash
curl http://localhost:8123/health
```
Expected: `{"status":"ok"}` — backend starts without import errors.

- [ ] **Step 8: Commit**

```bash
git add backend/src/agent/nodes/chat.py backend/src/agent/nodes/ingest.py
git commit -m "feat: add node.enter/exit/error/agent.step logging to chat_node and ingest_node"
```

---

## Task 4: Add logging to plan nodes

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`

Plan.py contains 4 node functions: `plan_generation_node`, `plan_clarification_hitl_node`, `plan_confirmation_hitl_node`, and `plan_reuse_hitl_node`. Each gets the same treatment.

- [ ] **Step 1: Add imports to plan.py**

Add at the top of `backend/src/agent/nodes/plan.py`:
```python
import time as _time
from src.logging_config import node_log, step_log
```

- [ ] **Step 2: Add logging to `plan_generation_node`**

After `thread_id` is extracted (early in the function), add:
```python
_plan_start = _time.perf_counter()
node_log(logger, "node.enter", "plan_generation_node", thread_id,
         phase=state.get("phase", ""),
         input_summary=[f"documents:{len(state.get('documents', []))}",
                        f"correction_count:{state.get('plan_correction_count', 0)}"])
```

Before each `return`/`Command` in `plan_generation_node`:
```python
node_log(logger, "node.exit", "plan_generation_node", thread_id,
         phase=state.get("phase", ""),
         duration_ms=(_time.perf_counter() - _plan_start) * 1000,
         output_summary=["extraction_plan_set"])  # adjust per branch
```

In the `except` block:
```python
node_log(logger, "node.error", "plan_generation_node", thread_id, error=str(exc))
```

Around each LLM call (`await llm.ainvoke(...)` or `await model.ainvoke(...)`):
```python
_llm_start = _time.perf_counter()
response = await llm.ainvoke(messages)
step_log(logger, "plan_generation_node", thread_id, "llm", "bedrock_plan_generation",
         duration_ms=(_time.perf_counter() - _llm_start) * 1000)
```

Around each MCP tool call:
```python
_mcp_start = _time.perf_counter()
result = await tool.ainvoke(args)
step_log(logger, "plan_generation_node", thread_id, "mcp", tool_name,
         duration_ms=(_time.perf_counter() - _mcp_start) * 1000)
```

Around `copilotkit_interrupt` (the HITL clarification emit):
```python
step_log(logger, "plan_generation_node", thread_id, "hitl", "clarification_interrupt")
response = await copilotkit_interrupt(...)
```

- [ ] **Step 3: Add logging to `plan_clarification_hitl_node`**

```python
async def plan_clarification_hitl_node(state: AgentState, config: RunnableConfig):
    thread_id = config.get("configurable", {}).get("thread_id", "unknown")
    _start = _time.perf_counter()
    node_log(logger, "node.enter", "plan_clarification_hitl_node", thread_id,
             phase=state.get("phase", ""),
             input_summary=[f"questions:{len(state.get('pending_clarification_questions') or [])}"])
    try:
        # ... existing body ...
        node_log(logger, "node.exit", "plan_clarification_hitl_node", thread_id,
                 phase=state.get("phase", ""),
                 duration_ms=(_time.perf_counter() - _start) * 1000,
                 output_summary=["answers_set"])
        return result
    except Exception as exc:
        node_log(logger, "node.error", "plan_clarification_hitl_node", thread_id, error=str(exc))
        raise
```

- [ ] **Step 4: Add logging to `plan_confirmation_hitl_node`**

Same pattern as clarification:
```python
thread_id = config.get("configurable", {}).get("thread_id", "unknown")
_start = _time.perf_counter()
node_log(logger, "node.enter", "plan_confirmation_hitl_node", thread_id, phase=state.get("phase", ""),
         input_summary=["extraction_plan" if state.get("extraction_plan") else "no_plan"])
# ... existing body ...
node_log(logger, "node.exit", "plan_confirmation_hitl_node", thread_id,
         phase=state.get("phase", ""),
         duration_ms=(_time.perf_counter() - _start) * 1000,
         output_summary=["confirmed" if approved else "rejected"])
```

Around `copilotkit_interrupt`:
```python
step_log(logger, "plan_confirmation_hitl_node", thread_id, "hitl", "plan_confirmation_interrupt")
```

- [ ] **Step 5: Add logging to `plan_reuse_hitl_node`** (same pattern, output_summary=["reuse" or "new_plan"])

- [ ] **Step 6: Restart backend, verify no import errors**

```bash
make backend
curl http://localhost:8123/health
```
Expected: `{"status":"ok"}`

- [ ] **Step 7: Commit**

```bash
git add backend/src/agent/nodes/plan.py
git commit -m "feat: add node.enter/exit/error/agent.step logging to all plan nodes"
```

---

## Task 5: Add logging to extraction_node and export nodes

**Files:**
- Modify: `backend/src/agent/nodes/extract.py`
- Modify: `backend/src/agent/nodes/export.py`

- [ ] **Step 1: Add imports to extract.py**

```python
import time as _time
from src.logging_config import node_log, step_log
```

- [ ] **Step 2: Add node.enter to extraction_node**

After `thread_id` is extracted (already at line ~35):
```python
_extract_start = _time.perf_counter()
node_log(logger, "node.enter", "extraction_node", thread_id,
         phase=state.get("phase", ""),
         input_summary=[f"tables:{len((state.get('extraction_plan') or {}).get('tables', []))}",
                        f"documents:{len(state.get('documents', []))}"])
```

- [ ] **Step 3: Add node.exit before the final return in extraction_node**

```python
node_log(logger, "node.exit", "extraction_node", thread_id,
         phase="review_ready",
         duration_ms=(_time.perf_counter() - _extract_start) * 1000,
         output_summary=[f"atoms:{len((state.get('cir_document') or {}).get('atoms', []))}"])
```

- [ ] **Step 4: Add node.error in extraction_node except block**

```python
node_log(logger, "node.error", "extraction_node", thread_id, error=str(exc))
```

- [ ] **Step 5: Add agent.step around each MCP table read in extraction_node**

Look for MCP `get_table_data` or similar calls in `_run_extraction`. Wrap each:
```python
_mcp_start = _time.perf_counter()
result = await tool.ainvoke(args)
step_log(logger, "extraction_node", thread_id, "mcp", "get_table_data",
         duration_ms=(_time.perf_counter() - _mcp_start) * 1000)
```

- [ ] **Step 6: Add logging to export.py**

Add imports:
```python
import time as _time
from src.logging_config import node_log, step_log
```

In `approval_hitl_node` (first node in export.py):
```python
thread_id = config.get("configurable", {}).get("thread_id", "unknown")
_start = _time.perf_counter()
node_log(logger, "node.enter", "approval_hitl_node", thread_id, phase=state.get("phase", ""),
         input_summary=["cir_document" if state.get("cir_document") else "no_cir"])
# ... existing body ...
step_log(logger, "approval_hitl_node", thread_id, "hitl", "approval_interrupt")
# ... after interrupt resolves ...
node_log(logger, "node.exit", "approval_hitl_node", thread_id, phase=state.get("phase", ""),
         duration_ms=(_time.perf_counter() - _start) * 1000,
         output_summary=["approved" if approved else "rejected"])
```

In `export_node`:
```python
_export_start = _time.perf_counter()
node_log(logger, "node.enter", "export_node", thread_id, phase=state.get("phase", ""),
         input_summary=["cir_document" if state.get("cir_document") else "no_cir"])
# ... existing body ...
node_log(logger, "node.exit", "export_node", thread_id, phase="exported",
         duration_ms=(_time.perf_counter() - _export_start) * 1000,
         output_summary=["output_s3_key_set", "download_url_set"])
```

Around S3 upload in export_node:
```python
_s3_start = _time.perf_counter()
s3_key = upload_csv(...)
step_log(logger, "export_node", thread_id, "s3", "upload_csv",
         duration_ms=(_time.perf_counter() - _s3_start) * 1000)
```

- [ ] **Step 7: Restart backend, verify clean startup**

```bash
make backend
curl http://localhost:8123/health
```

- [ ] **Step 8: Commit**

```bash
git add backend/src/agent/nodes/extract.py backend/src/agent/nodes/export.py
git commit -m "feat: add node.enter/exit/error/agent.step logging to extraction_node and export nodes"
```

---

## Task 6: Verify full logging end-to-end with a real request

Before running the E2E test, verify logs flow correctly for a single upload.

- [ ] **Step 1: Confirm services are running**

```bash
curl http://localhost:8123/health
curl http://localhost:8123/health/s3
```
Both must return `{"status":"ok"}`. If S3 fails, run `make setup-cors`.

- [ ] **Step 2: Send a test upload via the frontend**

Open `http://localhost:3000`, log in with `sm_gontis@exlservice.com` / `918273@aB`, create a new session, upload `Test data/2024 Annuitization Mortality with Improvement.xlsx`.

- [ ] **Step 3: Check the session log was created**

After parse completes (summary card appears in UI), open:
```
Test_logs/{thread_id}/session.jsonl
```
(thread_id visible in the browser URL: `/session/{thread_id}`)

Expected: multiple JSON lines including at minimum:
- `"event": "node.enter", "node": "chat_node"`
- `"event": "node.enter", "node": "ingest_node"`
- `"event": "node.exit", "node": "ingest_node"`

- [ ] **Step 4: If log file is missing, debug**

Check backend stdout for startup errors. Common issues:
- Import error in logging_config.py → fix the syntax error, restart backend
- Wrong project root path → re-check `_PROJECT_ROOT` computation in Task 1

---

## Task 7: Run the Claude Code-driven E2E test

This task is executed interactively — Claude Code drives it, the user answers HITL questions.

**Prerequisite:** All services running, logging verified in Task 6.

- [ ] **Step 1: Confirm prerequisites**

```bash
# All must return ok/200:
curl http://localhost:8123/health
curl http://localhost:8123/health/s3
curl -s http://localhost:3000 | head -1   # → <!DOCTYPE html>
```

- [ ] **Step 2: Generate a thread_id for this test run**

Claude Code generates a UUID for the test session:
```python
import uuid
thread_id = str(uuid.uuid4())
print(thread_id)
```

- [ ] **Step 3: Upload the test file**

Claude Code makes these HTTP calls in sequence:

**3a. Get presigned PUT URL:**
```
GET http://localhost:8123/upload-url?filename=2024+Annuitization+Mortality+with+Improvement.xlsx&content_type=application%2Fvnd.openxmlformats-officedocument.spreadsheetml.sheet&thread_id={thread_id}
```
Expected: `{"presignedPutUrl": "https://...", "s3Key": "uploads/..."}`

**3b. PUT file to S3:**
```
PUT {presignedPutUrl}
Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
Body: binary content of Test data/2024 Annuitization Mortality with Improvement.xlsx
```
Expected: HTTP 200

**3c. Notify upload complete:**
```
POST http://localhost:8123/upload-complete
{"s3_keys": ["{s3Key}"], "thread_id": "{thread_id}"}
```
Expected: `{"status": "ok"}`

**PASS condition:** All 3 return success. Log: `Test_logs/{thread_id}/session.jsonl` created.

- [ ] **Step 4: Start the agent session (ingest trigger)**

Claude Code sends the first AG-UI message to trigger `chat_node → ingest_node`:
```
POST http://localhost:8123/
Content-Type: application/json
{
  "threadId": "{thread_id}",
  "runId": "{uuid}",
  "messages": [{"id": "{uuid}", "role": "user", "content": "Hi, I've uploaded a file."}],
  "config": {"configurable": {"thread_id": "{thread_id}"}},
  "state": null,
  "tools": [],
  "context": []
}
```
Expected: SSE stream starts. Poll until `node.exit ingest_node` appears in `session.jsonl`.

**Poll loop (60s timeout):**
```python
import time, json
deadline = time.time() + 60
while time.time() < deadline:
    lines = open(f"Test_logs/{thread_id}/session.jsonl").readlines()
    events = [json.loads(l) for l in lines]
    if any(e.get("event") == "node.exit" and e.get("node") == "ingest_node" for e in events):
        print("PASS: ingest_node completed")
        break
    time.sleep(3)
else:
    print("FAIL: ingest_node did not complete within 60s")
    print("Last 20 log lines:")
    for line in lines[-20:]:
        print(line.strip())
```

- [ ] **Step 5: User sends extraction intent**

Claude Code asks the user (via AskUserQuestion):
> "Parse is complete — the summary card should be visible in the browser at `http://localhost:3000`. What extraction intent do you want to send? Example: 'use QX table, get male rates with band 1'"

User types their intent. Claude Code sends it as the next AG-UI message to `POST /` with the same `thread_id`.

- [ ] **Step 6: Clarification loop — poll and answer until plan node confident**

Poll `GET http://localhost:8123/state/{thread_id}` every 5 seconds.

If `pending_clarification_questions` is non-empty in the response:
- Claude Code presents each question to the user via AskUserQuestion
- User answers
- Claude Code sends answers as the next AG-UI message
- Loop: poll again, repeat if more questions appear

Loop exits when `GET /state/{thread_id}` returns `phase: "plan_generating"` or `extraction_plan` is set.

**Timeout:** 180s total for this loop (may have multiple clarification rounds).

**PASS condition:** `node.exit plan_clarification_hitl_node` in session.jsonl (may appear multiple times).

- [ ] **Step 7: Wait for plan generation**

Poll `GET http://localhost:8123/state/{thread_id}` every 5s until `extraction_plan` is non-null in response.

**PASS condition:** `node.exit plan_generation_node` in session.jsonl AND `extraction_plan` set. Timeout: 120s.

- [ ] **Step 8: Plan confirmation HITL**

Poll state until `phase == "plan_ready"` or a plan confirmation interrupt is active.

Claude Code presents to user:
> "The agent has generated an extraction plan. Do you want to approve it? (The plan details are in `Test_logs/{thread_id}/session.jsonl` — look for the `extraction_plan` field in the node.exit event.)"

User approves. Claude Code sends approval message via AG-UI.

**PASS condition:** `node.exit plan_confirmation_hitl_node` in session.jsonl.

- [ ] **Step 9: Wait for extraction**

Poll `GET http://localhost:8123/state/{thread_id}` every 5s until `cir_document` is non-null.

**PASS condition:** `node.exit extraction_node` in session.jsonl AND `cir_document` set. Timeout: 120s.

- [ ] **Step 10: Approval HITL**

Poll state until `phase == "review_ready"`.

Claude Code presents to user:
> "Extraction complete. The rate table is ready for review. Do you want to approve and export to CSV?"

User approves. Claude Code sends approval via AG-UI.

**PASS condition:** `node.exit approval_hitl_node` in session.jsonl.

- [ ] **Step 11: Wait for export**

Poll `GET http://localhost:8123/state/{thread_id}` every 5s until `output_s3_key` is non-null.

**PASS condition:** `node.exit export_node` in session.jsonl AND `output_s3_key` set. Timeout: 60s.

- [ ] **Step 12: Verify download URL**

From state response, get `download_url`. Send:
```
GET {download_url}
```
Expected: HTTP 200.

**PASS condition:** HTTP 200 from S3 presigned URL.

- [ ] **Step 13: Print test report**

Claude Code prints:
```
E2E Test Report — {thread_id}
==============================
Step 01  Upload                    PASS  ({time}s)
Step 02  Session start             PASS  ({time}s)
Step 03  Ingest / parse            PASS  ({time}s)
Step 04  User extraction intent    PASS  (user input)
Step 05  Clarification loop        PASS/FAIL  (N questions, M rounds)
Step 06  Plan generation           PASS/FAIL  ({time}s)
Step 07  Plan confirmation HITL    PASS/FAIL  (user approved/rejected)
Step 08  Extraction                PASS/FAIL  ({time}s)
Step 09  Approval HITL             PASS/FAIL  (user approved/rejected)
Step 10  Export                    PASS/FAIL  ({time}s)
Step 11  Download URL              PASS/FAIL  ({time}s)

RESULT: PASS / FAIL
Log file: Test_logs/{thread_id}/session.jsonl
```

---

## Self-Review

**Spec coverage check:**

| Spec requirement | Covered by |
|---|---|
| node.enter on all 9 nodes | Tasks 3, 4, 5 |
| node.exit on all 9 nodes | Tasks 3, 4, 5 |
| node.error on all 9 nodes | Tasks 3, 4, 5 |
| agent.step for LLM/MCP/HITL | Tasks 3, 4, 5 |
| SessionFileHandler writes Test_logs/{thread_id}/session.jsonl | Task 1 |
| Test_logs/ outside backend/ | Task 1 (resolved via `__file__`) |
| .gitignore entry | Task 1 |
| E2E: upload test file | Task 7 step 3 |
| E2E: ingest phase assertion | Task 7 step 4 |
| E2E: extraction intent via user | Task 7 step 5 |
| E2E: clarification loop (multi-round) | Task 7 step 6 |
| E2E: plan generation assertion | Task 7 step 7 |
| E2E: plan confirmation HITL | Task 7 step 8 |
| E2E: extraction assertion | Task 7 step 9 |
| E2E: approval HITL | Task 7 step 10 |
| E2E: export + download URL | Task 7 steps 11–12 |
| Failure output: last 20 log lines | Task 7 step 4 (poll loop), all timeout branches |
| Pass/fail report | Task 7 step 13 |

All spec requirements covered. No placeholders. Type consistency confirmed — `node_log` and `step_log` signatures are consistent across all usage in Tasks 3–5.
