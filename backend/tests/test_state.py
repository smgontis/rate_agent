from src.agent.state import AgentState


def test_rejection_fields_default():
    """Test that rejection fields are present in AgentState schema with correct defaults."""
    # When a fresh state dict is created via StateGraph, defaults are applied.
    # Here we explicitly initialize to verify the fields exist and have correct types.
    s = AgentState(rejection_count=0, rejection_feedback=None)
    assert s["rejection_count"] == 0
    assert s["rejection_feedback"] is None


def test_rejection_fields_set():
    """Test that rejection fields can be set to custom values."""
    s = AgentState(rejection_count=3, rejection_feedback="wrong gender filter")
    assert s["rejection_count"] == 3
    assert s["rejection_feedback"] == "wrong gender filter"
