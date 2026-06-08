import pytest
from unittest.mock import AsyncMock, patch
from langgraph.types import Command


def make_state(**kwargs):
    base = {
        "rejection_count": 0,
        "rejection_feedback": None,
        "render_summary_card": None,
        "render_extraction_plan": None,
        "render_rate_table": None,
        "agent_steps": [],
        "validation_result": None,
        "extraction_plan": {"tables": [], "summary_card": {}},
    }
    base.update(kwargs)
    return base


@pytest.mark.asyncio
async def test_rejection_routes_to_plan_generation():
    """Rejection routes to plan_generation_node with feedback in state."""
    state = make_state(rejection_count=0)
    config = {"configurable": {"thread_id": "test-thread"}}

    with patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.export.copilotkit_emit_message", new_callable=AsyncMock), \
         patch("src.agent.nodes.export.copilotkit_interrupt") as mock_interrupt:
        mock_interrupt.return_value = ('{"action": "rejected", "text": "wrong smoker filter"}', [])

        from src.agent.nodes.export import approval_hitl_node
        result = await approval_hitl_node(state, config)

    assert isinstance(result, Command)
    assert result.goto == "plan_generation_node"
    assert result.update["rejection_count"] == 1
    assert result.update["rejection_feedback"] == "wrong smoker filter"
    assert result.update["extraction_plan"]["pending_correction"] == "wrong smoker filter"


@pytest.mark.asyncio
async def test_rejection_cap_routes_to_start_over():
    """At rejection cap (5), route to start_over_node."""
    state = make_state(rejection_count=5)
    config = {"configurable": {"thread_id": "test-thread"}}

    with patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.export.copilotkit_emit_message", new_callable=AsyncMock), \
         patch("src.agent.nodes.export.copilotkit_interrupt") as mock_interrupt:
        mock_interrupt.return_value = ('{"action": "rejected", "text": "still wrong"}', [])

        from src.agent.nodes.export import approval_hitl_node
        result = await approval_hitl_node(state, config)

    assert isinstance(result, Command)
    assert result.goto == "start_over_node"


@pytest.mark.asyncio
async def test_approval_routes_to_export():
    """Approval routes to export_node."""
    state = make_state(rejection_count=0)
    config = {"configurable": {"thread_id": "test-thread"}}

    with patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.export.copilotkit_emit_message", new_callable=AsyncMock), \
         patch("src.agent.nodes.export.copilotkit_interrupt") as mock_interrupt:
        mock_interrupt.return_value = ('{"action": "approved"}', [])

        from src.agent.nodes.export import approval_hitl_node
        result = await approval_hitl_node(state, config)

    assert isinstance(result, Command)
    assert result.goto == "export_node"


@pytest.mark.asyncio
async def test_exception_routes_to_start_over_not_review_ready():
    """Exception handler must route to start_over_node, not the removed review_ready_node."""
    state = make_state()
    config = {"configurable": {"thread_id": "test-thread"}}

    with patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.export.copilotkit_emit_message", new_callable=AsyncMock), \
         patch("src.agent.nodes.export.copilotkit_interrupt", side_effect=RuntimeError("unexpected")):

        from src.agent.nodes.export import approval_hitl_node
        result = await approval_hitl_node(state, config)

    assert isinstance(result, Command)
    assert result.goto == "start_over_node"
    assert result.goto != "review_ready_node"
