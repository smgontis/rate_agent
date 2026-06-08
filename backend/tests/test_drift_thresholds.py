"""Tests that drift/synthesis/plan thresholds are read from config, not hardcoded."""
import importlib


def test_drift_detector_uses_config_threshold(monkeypatch):
    import src.config as cfg_module
    original = cfg_module.config.drift_threshold
    monkeypatch.setattr(cfg_module.config, "drift_threshold", 0.99)
    import src.agent.reviewers.drift_detector as dd
    importlib.reload(dd)
    assert dd.DRIFT_THRESHOLD == 0.99
    cfg_module.config.drift_threshold = original
    importlib.reload(dd)


def test_synthesis_uses_config_threshold(monkeypatch):
    import src.config as cfg_module
    original = cfg_module.config.synthesis_threshold
    monkeypatch.setattr(cfg_module.config, "synthesis_threshold", 99)
    import src.agent.reviewers.synthesis as syn
    importlib.reload(syn)
    assert syn.SYNTHESIS_THRESHOLD == 99
    cfg_module.config.synthesis_threshold = original
    importlib.reload(syn)


def test_plan_uses_config_max_corrections(monkeypatch):
    import src.config as cfg_module
    original_max = cfg_module.config.max_corrections
    monkeypatch.setattr(cfg_module.config, "max_corrections", 5)
    import src.agent.nodes.plan as plan_module
    importlib.reload(plan_module)
    assert plan_module._MAX_CORRECTIONS == 5
    # Reload module with original config value so subsequent tests are not affected
    cfg_module.config.max_corrections = original_max
    importlib.reload(plan_module)
