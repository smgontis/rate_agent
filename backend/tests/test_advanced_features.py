import pytest
from unittest.mock import AsyncMock, patch
from langgraph.types import Command
from langchain_core.messages import HumanMessage, AIMessage


def make_state(**kwargs):
    base = {
        "phase": "exported",
        "s3_keys": [],
        "documents": [{"doc_id": "doc1", "filename": "rates.xlsx", "type": "excel",
                        "s3_key": "session/rates.xlsx", "local_path": "", "session_id": "test"}],
        "extraction_plan": {"tables": [{"table_id": 1, "rate_type": "PR", "schema_type": "age_duration"}]},
        "messages": [HumanMessage(content="The rates for age 40 look wrong — re-extract with smoker separated")],
        "model_id": None,
        "agent_steps": [],
        "download_url": "https://example.com/rates.csv",
        "plan_correction_count": 0,
        "rejection_count": 0,
    }
    base.update(kwargs)
    return base


@pytest.mark.asyncio
async def test_post_export_correction_routes_to_plan_generation():
    """B14: after export, new human message routes to plan_generation_node."""
    state = make_state(phase="exported")
    config = {"configurable": {"thread_id": "test"}}

    with patch("src.agent.nodes.chat.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.chat.copilotkit_emit_message", new_callable=AsyncMock):
        from src.agent.nodes.chat import chat_node
        result = await chat_node(state, config)

    assert isinstance(result, Command), f"Expected Command, got {type(result)}: {result}"
    assert result.goto == "plan_generation_node", f"Expected goto=plan_generation_node, got {result.goto}"
    pending_corr = result.update.get("extraction_plan", {}).get("pending_correction")
    assert pending_corr is not None, f"Expected pending_correction to be set, got: {result.update}"


@pytest.mark.asyncio
async def test_post_export_ai_message_does_not_reroute():
    """B14: if last message is AI (not human), no re-route."""
    state = make_state(phase="exported")
    state["messages"] = [AIMessage(content="Export complete.")]
    config = {"configurable": {"thread_id": "test"}}

    with patch("src.agent.nodes.chat.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.chat.ChatBedrockConverse") as mock_llm_cls:
        mock_llm = mock_llm_cls.return_value
        mock_response = AIMessage(content="Export is complete.")
        mock_llm.astream = AsyncMock(return_value=iter([mock_response]))
        from src.agent.nodes.chat import chat_node
        result = await chat_node(state, config)

    # Should NOT route to plan_generation_node
    if isinstance(result, Command):
        assert result.goto != "plan_generation_node"


def test_detect_plan_reuse_intent():
    """B16: messages like 'apply same plan to Sheet 2' detected as reuse intent."""
    from src.agent.nodes.chat import _detect_plan_reuse_intent

    assert _detect_plan_reuse_intent("apply same plan to Sheet 2") is not None
    assert _detect_plan_reuse_intent("use this plan for product 2") is not None
    assert _detect_plan_reuse_intent("apply plan to Sheet 7") is not None
    assert _detect_plan_reuse_intent("same plan Sheet 3") is not None
    assert _detect_plan_reuse_intent("extract COI rates from Table 1") is None
    assert _detect_plan_reuse_intent("get rates") is None


@pytest.mark.asyncio
async def test_plan_reuse_routes_to_reuse_node():
    """B16: reuse message with active plan routes to plan_reuse_hitl_node."""
    state = make_state(phase="review_ready")
    state["messages"] = [HumanMessage(content="apply same plan to Sheet 2")]
    config = {"configurable": {"thread_id": "test"}}

    with patch("src.agent.nodes.chat.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.chat.copilotkit_emit_message", new_callable=AsyncMock):
        from src.agent.nodes.chat import chat_node
        result = await chat_node(state, config)

    assert isinstance(result, Command)
    assert result.goto == "plan_reuse_hitl_node"
    assert result.update.get("reuse_target_sheet") is not None


def test_graph_has_plan_reuse_node():
    """B16: plan_reuse_hitl_node must be registered in the graph."""
    from src.agent.graph import builder
    assert "plan_reuse_hitl_node" in builder.nodes
