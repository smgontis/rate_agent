# Backend Logging Enhancement & E2E Test Design

**Date:** 2026-06-08  
**Status:** Approved  
**Scope:** Backend only (frontend E2E is a separate future track)

---

## Problem

The LangGraph agent pipeline breaks after parse completes — plan generation hangs indefinitely with no visibility into which node failed or why. There is no way to trace a session's execution after the fact because logs only go to stdout and are lost when the terminal closes.

---

## Goals

1. Every agent node emits structured log events at entry, exit, error, and each LLM/tool step
2. Logs for each session are persisted to `Test_logs/{thread_id}/session.jsonl` outside the backend folder
3. A Claude Code-driven interactive E2E test walks the full pipeline using a real test file, pausing at each HITL interrupt to ask the user for answers, and asserting each phase completes within a timeout

---

## Track 1 — Structured Logging Enhancement

### Log Events

Four event types added to every agent node:

| Event | When emitted | Required fields |
|---|---|---|
| `node.enter` | First line of node function | `node`, `thread_id`, `phase`, `input_summary` |
| `node.exit` | Last line before return | `node`, `thread_id`, `phase`, `duration_ms`, `output_summary` |
| `node.error` | Inside every except block | `node`, `thread_id`, `error`, `traceback` |
| `agent.step` | Each LLM call, MCP tool call, HITL emit | `node`, `step_type` (llm/mcp/hitl), `step_name`, `duration_ms` |

`input_summary` and `output_summary` are lightweight — just which state fields are non-empty (not the full values).

### Nodes Covered

All 9 nodes in `backend/src/agent/graph.py`:
- `chat_node`
- `ingest_node`
- `plan_generation_node`
- `plan_clarification_hitl_node`
- `plan_confirmation_hitl_node`
- `extraction_node`
- `approval_hitl_node`
- `export_node`
- `start_over_node`

### SessionFileHandler

A new Python logging `FileHandler` subclass (`backend/src/logging_config.py`) that:
- Activates when a `thread_id` is set in the `log_context` ContextVar
- Writes every JSON log line to `Test_logs/{thread_id}/session.jsonl`
- Creates `Test_logs/{thread_id}/` on first write (no pre-creation needed)
- Path is relative to the project root (`LAI-1393/`), resolved at startup via `__file__`

### Log File Location

```
LAI-1393/
  Test_logs/
    {thread_id}/
      session.jsonl     ← one JSON object per line, appended in real time
  backend/
  frontend/
```

---

## Track 2 — Claude Code-Driven E2E Test

### Approach

Claude Code drives the test interactively by making direct HTTP calls to the running backend and polling the LangGraph checkpoint state. When a HITL interrupt fires, Claude Code reads the interrupt payload and presents the questions to the user via `AskUserQuestion`. The user answers here in VS Code, and Claude Code submits the answers back to the backend.

No pytest script is needed for the interactive portion. The session log in `Test_logs/` is written in real time and read on failure to show exactly where the pipeline stopped.

### Prerequisites

All services must be running before the test starts:
- `make dev` — starts Postgres, PDF MCP, Excel MCP, backend (:8123), frontend (:3000)
- AWS credentials valid (`curl http://localhost:8123/health/s3` returns ok)
- S3 CORS applied to `gen-ai-dev-team` bucket

### Test File

```
Test data/2024 Annuitization Mortality with Improvement.xlsx
```

### Step Sequence

| Step | Action | Pass Condition | Timeout |
|---|---|---|---|
| 1 | Upload file via `GET /upload-url` + `PUT` to S3 + `POST /upload-complete` | HTTP 200 from `/upload-complete`, S3 key confirmed | 30s |
| 2 | Send first message to start session (`POST /`) | AG-UI stream starts, `thread_id` assigned | 10s |
| 3 | Poll checkpoint — wait for ingest to complete | `node.exit ingest_node` in `session.jsonl`, `documents` non-empty in state | 60s |
| 4 | **User sends extraction intent** — user types intent in chat (e.g. "use QX table, get male rates with band as 1") | Message submitted to backend | User-driven |
| 5 | **HITL: Clarification loop** — plan node is not yet confident; reads `pending_clarification_questions` from state, presents each question to user, submits answers; loop repeats for follow-up questions until plan node is satisfied | All clarification rounds complete, graph exits clarification loop | User-driven (each round) |
| 6 | Poll checkpoint — plan node now confident, generates the plan | `node.exit plan_generation_node` in `session.jsonl`, `extraction_plan` set in state | 120s |
| 7 | **HITL: Plan confirmation** — present plan summary to user, ask approve/reject | User approves, `node.exit plan_confirmation_hitl_node` | User-driven |
| 8 | Poll checkpoint — wait for extraction | `node.exit extraction_node` in `session.jsonl`, `cir_document` non-empty | 120s |
| 9 | **HITL: Approval** — present rate table summary to user, ask approve/reject | User approves, `node.exit approval_hitl_node` | User-driven |
| 10 | Poll checkpoint — wait for export | `node.exit export_node` in `session.jsonl`, `output_s3_key` set in state | 60s |
| 11 | Verify download URL | `GET {download_url}` returns HTTP 200 | 10s |

### Clarification Loop (Step 5)

The clarification loop runs **before** plan generation — the plan node asks questions until it has enough confidence to build a plan. The loop may fire multiple rounds of follow-up questions.

Handling:
1. Poll checkpoint — if `pending_clarification_questions` is set → clarification interrupt is active
2. Present each question to the user here in Claude Code
3. User answers; answers submitted back to backend
4. Poll again — if another clarification interrupt fires, repeat from step 1
5. Loop exits when checkpoint advances to `plan_generation_node` (plan is being built)

### Failure Handling

On any timeout or assertion failure:
1. Print the last 20 lines of `Test_logs/{thread_id}/session.jsonl`
2. Print the current LangGraph checkpoint state summary (phase, which fields are set)
3. Report which step failed and how long it waited
4. Leave the session open (do not reset) so the state can be inspected manually

### Pass/Fail Report

At the end of the test, Claude Code prints:

```
E2E Test Report — {thread_id}
==============================
Step 01  Upload                    PASS  (2.1s)
Step 02  Session start             PASS  (0.8s)
Step 03  Ingest / parse            PASS  (14.2s)
Step 04  User extraction intent    PASS  (user input)
Step 05  Clarification loop        PASS  (user input, 2 rounds, 3 questions)
Step 06  Plan generation           PASS  (38.7s)
Step 07  Plan confirmation HITL    PASS  (user approved)
Step 08  Extraction                PASS  (22.4s)
Step 09  Approval HITL             PASS  (user approved)
Step 10  Export                    PASS  (8.1s)
Step 11  Download URL              PASS  (0.3s)

RESULT: PASS — full pipeline completed
Log file: Test_logs/{thread_id}/session.jsonl
```

---

## Out of Scope (Frontend E2E — Separate Track)

- Playwright browser tests for UI rendering
- Phase dot color assertions
- Rate table layout (BUG-025)
- Plan JSON leak in chat (BUG-026)

---

## Files Changed

### New
- `Test_logs/` — directory at project root (git-ignored)
- `.gitignore` entry for `Test_logs/`

### Modified
- `backend/src/logging_config.py` — add `SessionFileHandler`, wire into `setup_logging()`
- `backend/src/agent/nodes/chat.py` — add node.enter/exit/error/agent.step log calls
- `backend/src/agent/nodes/ingest.py` — add node.enter/exit/error/agent.step log calls
- `backend/src/agent/nodes/plan.py` — add node.enter/exit/error/agent.step log calls
- `backend/src/agent/nodes/extract.py` — add node.enter/exit/error/agent.step log calls
- `backend/src/agent/nodes/export.py` — add node.enter/exit/error/agent.step log calls
