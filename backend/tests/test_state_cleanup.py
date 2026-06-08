import typing

from src.agent.state import AgentState


def test_plan_correction_count_field_exists():
    """B1: field must be named plan_correction_count, not correction_count."""
    hints = typing.get_type_hints(AgentState)
    assert "plan_correction_count" in hints
    assert "correction_count" not in hints


def test_plan_correction_count_set():
    s = AgentState(plan_correction_count=3)
    assert s["plan_correction_count"] == 3


def test_render_summary_card_not_in_state():
    """B3: render_summary_card must not exist in AgentState."""
    import typing
    hints = typing.get_type_hints(AgentState)
    assert "render_summary_card" not in hints


def test_render_rate_table_not_in_state():
    """B3: render_rate_table must not exist in AgentState."""
    import typing
    hints = typing.get_type_hints(AgentState)
    assert "render_rate_table" not in hints


def test_render_extraction_plan_still_in_state():
    """render_extraction_plan must stay — plan card migration is deferred."""
    import typing
    hints = typing.get_type_hints(AgentState)
    assert "render_extraction_plan" in hints
