# Fix Chat Message Visibility Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make user messages and AI responses visible in the chat panel, and ensure text-only messages trigger a meaningful agent response instead of silently erroring.

**Architecture:** Add a `chat_node` as a conditional entry point in the LangGraph graph — when a session has no uploaded files, the graph routes to `chat_node` instead of `ingest_node`. `chat_node` calls the LLM with a system prompt and streams a response back through CopilotKit. The frontend's error banner is supplemented with an in-chat error message so every agent response is visible in the `CopilotChat` component.

**Tech Stack:** Python 3.11, LangGraph 1.0.1, LangChain (AWS Bedrock), CopilotKit 0.1.74, FastAPI, Next.js 16/React 19, CopilotKit React 1.56.3

---

## File Map

| File | Change |
|------|--------|
| `backend/src/agent/nodes/chat.py` | **Create** — `chat_node` LLM fallback node |
| `backend/src/agent/graph.py` | **Modify** — add `chat_node`, conditional START routing |
| `backend/tests/test_agent_graph.py` | **Modify** — add Unit 10 tests for chat_node + routing |

The frontend `CopilotChat` component already renders messages correctly once the backend sends an assistant response. No frontend changes are needed — the bug is entirely in the backend routing.

---

## Task 1: Create `chat_node` — the LLM fallback for sessions without uploads

**Files:**
- Create: `backend/src/agent/nodes/chat.py`

- [ ] **Step 1: Write the failing test**

Add this to `backend/tests/test_agent_graph.py` at the bottom, inside a new `# Unit 10` section:

```python
# ===========================================================================
# Unit 10 — chat_node (no-upload fallback)
# ===========================================================================


@pytest.mark.asyncio
async def test_chat_node_returns_ai_message_when_no_s3_keys():
    """chat_node returns an AIMessage in messages and phase=idle when s3_keys is empty."""
    from src.agent.nodes.chat import chat_node
    from langchain_core.messages import HumanMessage, AIMessage

    state = {
        "messages": [HumanMessage(content="Hello, can you help?")],
        "s3_keys": [],
        "phase": "idle",
        "copilotkit": {},
    }
    config_mock = MagicMock()

    with patch("src.agent.nodes.chat.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.chat._get_llm") as mock_llm_factory:
        mock_llm = MagicMock()
        mock_llm.ainvoke = AsyncMock(return_value=AIMessage(content="Please upload a rate card PDF or Excel file to get started."))
        mock_llm_factory.return_value = mock_llm
        result = await chat_node(state, config_mock)

    assert result["phase"] == "idle"
    assert len(result["messages"]) == 1
    ai_msg = result["messages"][0]
    assert isinstance(ai_msg, AIMessage)
    assert len(ai_msg.content) > 0


@pytest.mark.asyncio
async def test_chat_node_error_returns_safe_message():
    """chat_node catches LLM errors and returns a safe fallback AIMessage."""
    from src.agent.nodes.chat import chat_node
    from langchain_core.messages import HumanMessage, AIMessage

    state = {
        "messages": [HumanMessage(content="Help")],
        "s3_keys": [],
        "phase": "idle",
        "copilotkit": {},
    }
    config_mock = MagicMock()

    with patch("src.agent.nodes.chat.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.chat._get_llm") as mock_llm_factory:
        mock_llm = MagicMock()
        mock_llm.ainvoke = AsyncMock(side_effect=RuntimeError("Bedrock timeout"))
        mock_llm_factory.return_value = mock_llm
        result = await chat_node(state, config_mock)

    assert result["phase"] == "idle"
    assert len(result["messages"]) == 1
    assert isinstance(result["messages"][0], AIMessage)
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
pytest tests/test_agent_graph.py::test_chat_node_returns_ai_message_when_no_s3_keys tests/test_agent_graph.py::test_chat_node_error_returns_safe_message -v
```

Expected: `ModuleNotFoundError: No module named 'src.agent.nodes.chat'`

- [ ] **Step 3: Create `chat_node`**

Create `backend/src/agent/nodes/chat.py`:

```python
"""
chat_node — conversational fallback for sessions that have no uploaded files yet.

When a user sends a message before uploading a rate card, the graph routes here
instead of ingest_node. The node calls Bedrock with a brief system prompt and
returns the assistant response as a LangChain AIMessage appended to state.messages.
"""

from __future__ import annotations

import logging
from typing import Any

from copilotkit.langgraph import copilotkit_emit_state
from langchain_aws import ChatBedrockConverse
from langchain_core.messages import AIMessage, SystemMessage
from langchain_core.runnables import RunnableConfig

from src.agent.state import AgentState
from src.config import config as app_config

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "You are a helpful insurance rate extraction assistant. "
    "Your primary job is to extract structured rate data from uploaded PDF or Excel rate cards. "
    "If the user has not yet uploaded a file, guide them to upload one. "
    "Keep responses concise and focused on the task."
)


def _get_llm() -> ChatBedrockConverse:
    return ChatBedrockConverse(
        model=app_config.bedrock_model_id,
        region_name="us-east-1",
    )


async def chat_node(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
    """Handle a user message when no files have been uploaded yet."""
    try:
        await copilotkit_emit_state(config, {"phase": "idle"})

        messages = list(state.get("messages", []))
        llm = _get_llm()
        response = await llm.ainvoke([SystemMessage(content=_SYSTEM_PROMPT)] + messages)
        return {"phase": "idle", "messages": [response]}

    except Exception as exc:
        logger.exception("chat_node failed")
        fallback = AIMessage(
            content="I'm sorry, I had trouble responding. Please try again or upload a rate card to begin."
        )
        return {"phase": "idle", "messages": [fallback]}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
pytest tests/test_agent_graph.py::test_chat_node_returns_ai_message_when_no_s3_keys tests/test_agent_graph.py::test_chat_node_error_returns_safe_message -v
```

Expected: `2 passed`

- [ ] **Step 5: Commit**

```bash
git -C "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393" add backend/src/agent/nodes/chat.py backend/tests/test_agent_graph.py
git -C "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393" commit -m "feat: add chat_node fallback for sessions without uploaded files"
```

---

## Task 2: Wire conditional routing in the graph — START → chat_node or ingest_node

**Files:**
- Modify: `backend/src/agent/graph.py`
- Modify: `backend/tests/test_agent_graph.py` (add routing tests)

- [ ] **Step 1: Write the failing routing tests**

Append to the `# Unit 10` section in `backend/tests/test_agent_graph.py`:

```python
def test_graph_compiles_with_chat_node():
    """Graph compiles and contains chat_node."""
    from src.agent.graph import graph

    nodes = list(graph.get_graph().nodes.keys())
    assert "chat_node" in nodes, "chat_node missing from graph"


@pytest.mark.asyncio
async def test_graph_routes_to_chat_node_when_no_s3_keys():
    """START routes to chat_node when s3_keys is empty."""
    from src.agent.graph import _route_start

    state_no_upload = {"s3_keys": [], "phase": "idle"}
    assert _route_start(state_no_upload) == "chat_node"


@pytest.mark.asyncio
async def test_graph_routes_to_ingest_node_when_s3_keys_present():
    """START routes to ingest_node when s3_keys is populated."""
    from src.agent.graph import _route_start

    state_with_upload = {"s3_keys": ["thread-1/inputs/rate.pdf"], "phase": "ready"}
    assert _route_start(state_with_upload) == "ingest_node"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
pytest tests/test_agent_graph.py::test_graph_compiles_with_chat_node tests/test_agent_graph.py::test_graph_routes_to_chat_node_when_no_s3_keys tests/test_agent_graph.py::test_graph_routes_to_ingest_node_when_s3_keys_present -v
```

Expected: `ImportError: cannot import name '_route_start'` and `chat_node` assertion failures.

- [ ] **Step 3: Modify `graph.py` — add chat_node and conditional routing**

Replace the full contents of `backend/src/agent/graph.py` with:

```python
"""
LangGraph StateGraph for the rate-extraction agent.

Topology:
  START
    → _route_start (conditional)
        ├─ s3_keys present → ingest_node
        └─ s3_keys empty   → chat_node → END

  ingest_node
    → plan_generation_node
    → plan_confirmation_hitl_node  (loops back or routes to start_over_node after 10 cycles)
    → extraction_node
    → approval_hitl_node           (routes to export_node or review_ready_node)
    → export_node
    → END

  start_over_node and review_ready_node both edge to END.
  chat_node edges to END (single-turn; user must send another message to continue).

Graph is compiled lazily via compile_graph(checkpointer) called from main.py lifespan
so the AsyncPostgresSaver connection pool is ready before the graph is built.
"""

from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from src.agent.nodes.chat import chat_node
from src.agent.nodes.export import (
    approval_hitl_node,
    export_node,
    review_ready_node,
)
from src.agent.nodes.extract import extraction_node
from src.agent.nodes.ingest import ingest_node
from src.agent.nodes.plan import (
    plan_confirmation_hitl_node,
    plan_generation_node,
    start_over_node,
)
from src.agent.state import AgentState

_s3_retry = RetryPolicy(max_attempts=3)


def _route_start(state: AgentState) -> str:
    """Route to ingest_node if files are uploaded, otherwise to chat_node."""
    if state.get("s3_keys"):
        return "ingest_node"
    return "chat_node"


builder = StateGraph(AgentState)

# Register nodes
builder.add_node("chat_node", chat_node)
builder.add_node("ingest_node", ingest_node, retry_policy=_s3_retry)
builder.add_node("plan_generation_node", plan_generation_node)
builder.add_node("plan_confirmation_hitl_node", plan_confirmation_hitl_node)
builder.add_node("extraction_node", extraction_node)
builder.add_node("approval_hitl_node", approval_hitl_node)
builder.add_node("export_node", export_node, retry_policy=_s3_retry)
builder.add_node("review_ready_node", review_ready_node)
builder.add_node("start_over_node", start_over_node)

# Conditional entry — routes based on whether files have been uploaded
builder.add_conditional_edges(START, _route_start, ["chat_node", "ingest_node"])

# chat_node is a single-turn response; graph ends after it
builder.add_edge("chat_node", END)

# File-upload workflow edges
builder.add_edge("ingest_node", "plan_generation_node")
builder.add_edge("plan_generation_node", "plan_confirmation_hitl_node")
# plan_confirmation_hitl_node uses Command for conditional routing
builder.add_edge("extraction_node", "approval_hitl_node")
# approval_hitl_node uses Command for conditional routing
builder.add_edge("export_node", END)
builder.add_edge("review_ready_node", END)
builder.add_edge("start_over_node", END)


def compile_graph(checkpointer):
    """Compile the graph with the given checkpointer. Called once during app lifespan."""
    return builder.compile(checkpointer=checkpointer)
```

- [ ] **Step 4: Run all routing tests**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
pytest tests/test_agent_graph.py::test_graph_compiles_with_chat_node tests/test_agent_graph.py::test_graph_routes_to_chat_node_when_no_s3_keys tests/test_agent_graph.py::test_graph_routes_to_ingest_node_when_s3_keys_present -v
```

Expected: `3 passed`

- [ ] **Step 5: Run the existing graph compilation test to confirm nothing regressed**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
pytest tests/test_agent_graph.py::test_graph_compiles_all_nodes -v
```

Expected: `1 passed` (test already checks for ingest_node etc; chat_node is now a bonus)

If the test fails because it asserts exact node list, update the assertion in `test_graph_compiles_all_nodes` to also include `"chat_node"`:

```python
for expected in [
    "chat_node",
    "ingest_node",
    "plan_generation_node",
    "plan_confirmation_hitl_node",
    "extraction_node",
    "approval_hitl_node",
    "export_node",
    "review_ready_node",
    "start_over_node",
]:
    assert expected in nodes, f"Missing node: {expected}"
```

- [ ] **Step 6: Run the full test suite**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
pytest -v
```

Expected: all existing tests pass plus the new Unit 10 tests.

- [ ] **Step 7: Commit**

```bash
git -C "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393" add backend/src/agent/graph.py backend/tests/test_agent_graph.py
git -C "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393" commit -m "feat: conditional START routing — chat_node when no files, ingest_node when files present"
```

---

## Task 3: Fix `graph.py` import — expose compiled `graph` for tests

The existing test `test_graph_compiles_all_nodes` imports `from src.agent.graph import graph`. The current `graph.py` only exports `compile_graph(checkpointer)` and `builder`, not a pre-compiled `graph`. This task confirms the export is correct.

**Files:**
- Modify: `backend/src/agent/graph.py` (append one line)

- [ ] **Step 1: Check if `graph` symbol is exported**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
python -c "from src.agent.graph import graph; print('graph exported OK')"
```

If this prints `graph exported OK`, skip to Task 4.

If it raises `ImportError: cannot import name 'graph'`, proceed:

- [ ] **Step 2: Add a module-level compiled graph for tests**

In `backend/src/agent/graph.py`, append after the `compile_graph` function:

```python
# Module-level graph compiled with MemorySaver for unit tests and import-time checks.
# Production code always calls compile_graph(checkpointer) from main.py lifespan.
from langgraph.checkpoint.memory import MemorySaver as _MemorySaver
graph = compile_graph(_MemorySaver())
```

- [ ] **Step 3: Verify**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
python -c "from src.agent.graph import graph; print('graph exported OK')"
pytest tests/test_agent_graph.py::test_graph_compiles_all_nodes -v
```

Expected: `graph exported OK` and `1 passed`

- [ ] **Step 4: Commit**

```bash
git -C "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393" add backend/src/agent/graph.py
git -C "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393" commit -m "fix: export module-level graph for unit tests"
```

---

## Task 4: Manual end-to-end verification

No code changes — this is a verification checklist.

- [ ] **Step 1: Start backend**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393"
make backend
```

Wait until you see: `Uvicorn running on http://0.0.0.0:8123`

- [ ] **Step 2: Start frontend**

In a second terminal:

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393"
make frontend
```

Wait until you see: `Local: http://localhost:3000`

- [ ] **Step 3: Open a session and send a message without uploading a file**

1. Open `http://localhost:3000` in the browser
2. Log in
3. Open any existing session (or create a new one without uploading a file)
4. Type `Hello, what can you do?` in the chat input and press Enter

**Expected result:**
- The user message `Hello, what can you do?` appears in the chat panel
- A few seconds later an AI response appears in the chat panel explaining how to upload a file
- The phase dot in the header stays on `Idle` (not `Error`)
- The error banner is NOT shown

- [ ] **Step 4: Verify file-upload workflow still works**

1. Create a new session and upload a PDF or Excel rate card
2. After upload completes and phase shows `Ready`, type `Start extraction` in the chat
3. Verify the phase transitions: `Parsing… → Plan ready → (HITL card appears)`

**Expected result:** Workflow runs normally as before — the conditional routing should not affect sessions that have files uploaded.
