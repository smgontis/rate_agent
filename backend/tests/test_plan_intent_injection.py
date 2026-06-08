"""Tests that gender/sheet filters from pre_plan_user_intent reach the system prompt."""
from src.agent.nodes.plan import _build_user_intent_context


def test_gender_filter_in_intent_context():
    intent = {"gender_filter": "Female", "rate_types": "Annuity Qx", "table_scope": "no", "include_modifiers": "no"}
    ctx = _build_user_intent_context(intent)
    assert "Female" in ctx
    assert "gender" in ctx.lower()
    # Should instruct LLM to set constants.gender
    assert "constants" in ctx.lower() or "ColGroup" in ctx


def test_sheet_selection_in_intent_context():
    intent = {"sheet_selection": "Qx Table", "rate_types": "Term Life", "table_scope": "no", "include_modifiers": "no"}
    ctx = _build_user_intent_context(intent)
    assert "Qx Table" in ctx


def test_empty_intent_returns_empty():
    ctx = _build_user_intent_context({})
    assert ctx == ""


def test_both_gender_and_sheet():
    intent = {"gender_filter": "Male", "sheet_selection": "Select Table", "rate_types": "Term Life", "table_scope": "no", "include_modifiers": "no"}
    ctx = _build_user_intent_context(intent)
    assert "Male" in ctx
    assert "Select Table" in ctx
