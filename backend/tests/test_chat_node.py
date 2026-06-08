"""
Tests for chat_node — the graph's new entry point.

Covers:
  - Pre-upload: message with s3_keys=[] → LLM called, AIMessage appended, phase=idle
  - Post-upload routing: s3_keys present → Command(goto="ingest_node"), no LLM call
  - Edge case: empty messages list → no crash
  - Error path: LLM raises → Command(goto=END) with phase=error
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END
from langgraph.types import Command


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_config():
    cfg = MagicMock()
    cfg.__getitem__ = MagicMock(return_value={})
    return cfg


def _make_astream(content: str):
    """Return a callable that yields a single fake chunk when used with async for."""
    async def _astream(*args, **kwargs):
        chunk = MagicMock()
        chunk.content = content
        yield chunk
    return _astream


def _make_astream_error(exc: Exception):
    """Return an astream callable that raises on first iteration."""
    async def _astream(*args, **kwargs):
        raise exc
        yield  # make it an async generator  # noqa: unreachable
    return _astream


# ---------------------------------------------------------------------------
# Pre-upload: no s3_keys → LLM reply → END
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_chat_node_no_upload_calls_llm_and_appends_ai_message():
    """Pre-upload message → LLM called, AIMessage in result, phase=idle."""
    from src.agent.nodes.chat import chat_node

    state = {
        "s3_keys": [],
        "messages": [HumanMessage(content="Hello, what can you do?")],
        "phase": "idle",
        "copilotkit": {},
    }

    with patch("src.agent.nodes.chat.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.chat.ChatBedrockConverse") as mock_bedrock:
        mock_llm = MagicMock()
        mock_llm.astream = _make_astream("Please upload a rate card to get started.")
        mock_bedrock.return_value = mock_llm

        result = await chat_node(state, _make_config())

    assert isinstance(result, Command)
    assert result.goto == END
    assert result.update["phase"] == "idle"
    messages = result.update["messages"]
    assert any(isinstance(m, AIMessage) for m in messages)
    ai_msgs = [m for m in messages if isinstance(m, AIMessage)]
    assert "upload" in ai_msgs[-1].content.lower() or len(ai_msgs[-1].content) > 0


@pytest.mark.asyncio
async def test_chat_node_no_upload_phase_stays_idle():
    """Pre-upload reply does not advance phase beyond idle."""
    from src.agent.nodes.chat import chat_node

    state = {
        "s3_keys": [],
        "messages": [HumanMessage(content="Hi")],
        "phase": "idle",
        "copilotkit": {},
    }

    with patch("src.agent.nodes.chat.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.chat.ChatBedrockConverse") as mock_bedrock:
        mock_llm = MagicMock()
        mock_llm.astream = _make_astream("Upload a file to begin.")
        mock_bedrock.return_value = mock_llm

        result = await chat_node(state, _make_config())

    assert result.update["phase"] == "idle"


# ---------------------------------------------------------------------------
# Post-upload routing: s3_keys present → ingest_node, no LLM call
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_chat_node_with_s3_keys_routes_to_ingest():
    """s3_keys present → Command(goto='ingest_node'), ack message in update, no LLM call."""
    from src.agent.nodes.chat import chat_node

    state = {
        "s3_keys": ["thread-abc/inputs/rates.pdf"],
        "messages": [HumanMessage(content="Process my file")],
        "phase": "idle",
        "copilotkit": {},
    }

    with patch("src.agent.nodes.chat.ChatBedrockConverse") as mock_bedrock:
        result = await chat_node(state, _make_config())

    assert isinstance(result, Command)
    assert result.goto == "ingest_node"
    mock_bedrock.assert_not_called()
    # Ack message is added directly to update["messages"] as an AIMessage
    ai_msgs = result.update.get("messages", [])
    assert len(ai_msgs) > 0
    assert isinstance(ai_msgs[0], AIMessage)
    assert "rates.pdf" in ai_msgs[0].content


@pytest.mark.asyncio
async def test_chat_node_with_s3_keys_does_not_mutate_state():
    """Routing to ingest_node must not mutate s3_keys, documents, or phase."""
    from src.agent.nodes.chat import chat_node

    state = {
        "s3_keys": ["thread-xyz/inputs/nav.pdf"],
        "messages": [HumanMessage(content="Start")],
        "phase": "idle",
        "copilotkit": {},
    }

    result = await chat_node(state, _make_config())

    assert isinstance(result, Command)
    assert result.goto == "ingest_node"
    # Ack message is added to messages, but s3_keys and phase must not change
    update = getattr(result, "update", None) or {}
    assert "s3_keys" not in update
    assert "phase" not in update


# ---------------------------------------------------------------------------
# Edge case: empty messages list → no crash
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_chat_node_empty_messages_no_crash():
    """Empty messages list → guard triggers → Command(goto=END), no LLM call."""
    from src.agent.nodes.chat import chat_node

    state = {
        "s3_keys": [],
        "messages": [],
        "phase": "idle",
        "copilotkit": {},
    }

    result = await chat_node(state, _make_config())

    assert isinstance(result, Command)
    assert result.goto == END


# ---------------------------------------------------------------------------
# Error path: LLM raises → phase=error, goto=END
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_chat_node_llm_error_returns_error_state():
    """LLM call raises → Command(goto=END) with phase=error and error message."""
    from src.agent.nodes.chat import chat_node

    state = {
        "s3_keys": [],
        "messages": [HumanMessage(content="Hello")],
        "phase": "idle",
        "copilotkit": {},
    }

    with patch("src.agent.nodes.chat.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.chat.ChatBedrockConverse") as mock_bedrock:
        mock_llm = MagicMock()
        mock_llm.astream = _make_astream_error(RuntimeError("Bedrock unavailable"))
        mock_bedrock.return_value = mock_llm

        result = await chat_node(state, _make_config())

    assert isinstance(result, Command)
    assert result.goto == END
    assert result.update["phase"] == "error"
    assert "Bedrock unavailable" in result.update["error"]


# ---------------------------------------------------------------------------
# Graph-level: chat_node is present and START edges to it
# ---------------------------------------------------------------------------


def test_graph_contains_chat_node():
    """Compiled graph includes chat_node in its node set."""
    from src.agent.graph import graph

    nodes = list(graph.get_graph().nodes.keys())
    assert "chat_node" in nodes


def test_graph_start_edges_to_chat_node():
    """START → chat_node is the sole entry edge (not ingest_node)."""
    from src.agent.graph import graph

    edges = list(graph.get_graph().edges)
    # Edges are (src, dst, data) 3-tuples in LangGraph
    start_targets = [dst for (src, dst, *_) in edges if src == "__start__"]
    assert "chat_node" in start_targets
    assert "ingest_node" not in start_targets
