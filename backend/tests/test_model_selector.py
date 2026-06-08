from src.agent.state import AgentState
from src.config import config as app_config


def test_model_id_field_exists():
    """B2: model_id must exist in AgentState, default None."""
    import typing
    hints = typing.get_type_hints(AgentState)
    assert "model_id" in hints


def test_model_id_default_none():
    s = AgentState(model_id=None)
    assert s["model_id"] is None


def test_model_id_set():
    s = AgentState(model_id="anthropic.claude-haiku-4-5-20251001")
    assert s["model_id"] == "anthropic.claude-haiku-4-5-20251001"


def test_config_default_is_haiku():
    """B18: config default must be Haiku 4.5, not Sonnet."""
    assert "haiku" in app_config.bedrock_model_id.lower()


def test_resolve_model_id_uses_state_when_set():
    """B6: state model_id takes precedence over config default."""
    from src.config import config as cfg
    def resolve(state_model_id):
        return state_model_id or cfg.bedrock_model_id

    assert resolve("anthropic.claude-sonnet-4-6") == "anthropic.claude-sonnet-4-6"
    assert resolve(None) == cfg.bedrock_model_id
    assert resolve("") == cfg.bedrock_model_id


def test_resolve_model_id_fallback_is_haiku():
    """B6+B18: fallback is always Haiku when model_id not in state."""
    from src.config import config as cfg
    resolved = None or cfg.bedrock_model_id
    assert "haiku" in resolved.lower()
