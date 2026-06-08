import json
from src.agent.tools.agent_tools import ask_clarifying_questions


def test_ask_clarifying_questions_returns_clarify_signal():
    questions = [
        {
            "question_id": "rate_id",
            "question": "What is the Rate ID?",
            "question_type": "resolution",
            "field": "rate_id",
            "required": True,
        }
    ]
    result = ask_clarifying_questions.invoke({"questions": questions})
    assert result.startswith("__CLARIFY__:")
    parsed = json.loads(result.split(":", 1)[1])
    assert parsed[0]["question_id"] == "rate_id"
    assert parsed[0]["required"] is True


def test_ask_clarifying_questions_confirmation_type():
    questions = [
        {
            "question_id": "schema_type",
            "question": "I detected AGE_DURATION — does that look right?",
            "question_type": "confirmation",
            "field": "schema_type",
            "proposed_value": "age_duration",
            "options": ["age_duration", "attained_age", "declared_interest"],
            "required": False,
        }
    ]
    result = ask_clarifying_questions.invoke({"questions": questions})
    parsed = json.loads(result.split(":", 1)[1])
    assert parsed[0]["question_type"] == "confirmation"
    assert parsed[0]["proposed_value"] == "age_duration"


def test_plan_generation_node_render_plan_uses_state_not_ui():
    """B11: render_extraction_plan must come from state, not _ui (which is out of scope)."""
    import inspect
    import src.agent.nodes.plan as plan_mod
    source = inspect.getsource(plan_mod.plan_generation_node)
    assert '_ui.get("render_extraction_plan")' not in source
    assert 'state.get("render_extraction_plan")' in source


def test_run_plan_generation_resets_steps():
    """B5: _run_plan_generation must start with empty _steps, not read from ui_state."""
    import inspect
    import src.agent.nodes.plan as plan_mod
    source = inspect.getsource(plan_mod._run_plan_generation)
    assert 'list(_ui.get("agent_steps"' not in source
    assert '_ui.get("agent_steps"' not in source


def test_fast_path_removed():
    """B4: _CLARIFICATION_FIELD_MAP and _patch_plan_with_clarifications must not exist."""
    import src.agent.nodes.plan as plan_mod
    assert not hasattr(plan_mod, "_CLARIFICATION_FIELD_MAP")
    assert not hasattr(plan_mod, "_patch_plan_with_clarifications")


def test_ensure_mandatory_questions_injects_missing():
    """B8: rate_id and rate_type injected at front when missing."""
    from src.agent.nodes.plan import _ensure_mandatory_questions
    questions = [
        {"question_id": "schema_type", "question": "Schema?", "question_type": "confirmation",
         "field": "schema_type", "proposed_value": "age_duration", "required": False}
    ]
    result = _ensure_mandatory_questions(questions)
    fields = [q["field"] for q in result]
    assert "rate_id" in fields
    assert "rate_type" in fields


def test_ensure_mandatory_questions_no_duplicates():
    """B8: no duplicate injection when rate_id and rate_type already present."""
    from src.agent.nodes.plan import _ensure_mandatory_questions
    questions = [
        {"question_id": "rate_id", "question": "Rate ID?", "question_type": "resolution",
         "field": "rate_id", "required": True},
        {"question_id": "rate_type", "question": "Rate type?", "question_type": "resolution",
         "field": "rate_type", "required": True},
    ]
    result = _ensure_mandatory_questions(questions)
    assert sum(1 for q in result if q["field"] == "rate_id") == 1
    assert sum(1 for q in result if q["field"] == "rate_type") == 1


def test_needs_another_round_low_confidence():
    """B9: continue if confidence < 0.90 even when needs_clarification=False."""
    from src.agent.nodes.plan import _needs_another_round
    plan = {"tables": [{"needs_clarification": False, "confidence": 0.85}]}
    assert _needs_another_round(plan) is True


def test_needs_another_round_passes_when_both_gates_pass():
    """B9: stop when confidence >= 0.90 AND needs_clarification=False."""
    from src.agent.nodes.plan import _needs_another_round
    plan = {"tables": [{"needs_clarification": False, "confidence": 0.92}]}
    assert _needs_another_round(plan) is False


def test_needs_another_round_any_unclear_table():
    """B9: continue if any table needs clarification."""
    from src.agent.nodes.plan import _needs_another_round
    plan = {"tables": [
        {"needs_clarification": False, "confidence": 0.95},
        {"needs_clarification": True, "confidence": 0.91},
    ]}
    assert _needs_another_round(plan) is True


def test_normalise_questions_preserves_new_fields():
    """New fields must survive normalisation in plan_clarification_hitl_node."""
    from src.agent.nodes.plan import _normalise_questions
    raw = [
        {
            "question_id": "rate_id",
            "question": "Rate ID?",
            "question_type": "resolution",
            "field": "rate_id",
            "required": True,
        },
        "What is the gender filter?",  # legacy string format
    ]
    result = _normalise_questions(raw)
    assert result[0]["question_type"] == "resolution"
    assert result[0]["field"] == "rate_id"
    assert result[0]["required"] is True
    # Legacy string gets safe defaults
    assert result[1]["question_type"] == "resolution"
    assert result[1]["required"] is False


def test_normalise_questions_preserves_proposed_value():
    """proposed_value must pass through for confirmation questions."""
    from src.agent.nodes.plan import _normalise_questions
    raw = [
        {
            "question_id": "schema_type",
            "question": "Schema?",
            "question_type": "confirmation",
            "field": "schema_type",
            "proposed_value": "age_duration",
            "options": ["age_duration", "attained_age"],
            "required": False,
        }
    ]
    result = _normalise_questions(raw)
    assert result[0]["proposed_value"] == "age_duration"
    assert result[0]["options"] == ["age_duration", "attained_age"]
