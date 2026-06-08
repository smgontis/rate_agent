"""Tests that approval_hitl_node reads correct row counts."""
from unittest.mock import patch, AsyncMock, MagicMock


def _make_state(validation_total=0, cir_atoms=None):
    state = {
        "validation_result": {"flagged_count": 0, "total_rows": validation_total, "flags": []},
        "cir_document": {"atoms": cir_atoms or [], "source_file": "test.xlsx"},
    }
    return state


def test_approval_uses_cir_atoms_as_fallback():
    """When validation_result.total_rows=0, approval should use len(cir_document.atoms)."""
    from src.agent.nodes.export import _get_approval_row_counts
    state = _make_state(validation_total=0, cir_atoms=[{"rate": 1}] * 42)
    flagged, total = _get_approval_row_counts(state)
    assert total == 42


def test_approval_prefers_validation_result():
    from src.agent.nodes.export import _get_approval_row_counts
    state = _make_state(validation_total=100, cir_atoms=[{}] * 42)
    flagged, total = _get_approval_row_counts(state)
    assert total == 100
