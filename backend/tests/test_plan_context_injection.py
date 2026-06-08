"""Tests that user's initial message reaches plan generation system prompt."""
import pytest
from langchain_core.messages import HumanMessage
from src.agent.nodes.plan import _build_user_message_context


def test_user_message_included_in_context():
    messages = [HumanMessage(content="Please extract Female rates from Qx Table sheet")]
    ctx = _build_user_message_context(messages, pending_correction=None)
    assert "Female rates" in ctx
    assert "Qx Table" in ctx


def test_user_message_skipped_during_correction():
    messages = [HumanMessage(content="some message")]
    ctx = _build_user_message_context(messages, pending_correction="fix the rate_id")
    assert ctx == ""  # correction cycle: don't re-inject initial message


def test_empty_messages_returns_empty():
    ctx = _build_user_message_context([], pending_correction=None)
    assert ctx == ""


def test_list_content_blocks_extracted():
    messages = [HumanMessage(content=[{"type": "text", "text": "Extract from Tab A"}])]
    ctx = _build_user_message_context(messages, pending_correction=None)
    assert "Tab A" in ctx
