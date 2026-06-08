"""
Tests for matrix pivot extraction and flat extraction header-row guard.

All tests use mocked MCP tools — no real S3 or Excel needed.
"""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_read_excel_mock(rows: list[dict]) -> AsyncMock:
    """Return a mock read_data_from_excel tool that returns the given rows."""
    mock = AsyncMock()
    mock.ainvoke = AsyncMock(return_value=rows)
    return mock


def _make_doc_ref(sheet_name: str = "Qx Table") -> dict:
    return {
        "doc_id": "doc1",
        "s3_key": "test/file.xlsx",
        "type": "excel",
        "sheet_names": [sheet_name],
    }


def _matrix_plan(
    sheet_name: str = "Qx Table",
    header_rows_to_skip: int = 0,
    col_groups: list | None = None,
    rate_id: str = "2027IA",
    rate_type: str = "PM",
) -> dict:
    if col_groups is None:
        col_groups = [
            {"start": 1, "end": 2, "field": "age", "age_start": 40, "constants": {"gender": "Male"}},
            {"start": 3, "end": 4, "field": "age", "age_start": 40, "constants": {"gender": "Female"}},
        ]
    return {
        "table_id": 0,
        "doc_id": "doc1",
        "sheet_name": sheet_name,
        "extraction_mode": "matrix_pivot",
        "rate_id": rate_id,
        "rate_type": rate_type,
        "matrix_config": {
            "row_axis": {"field": "duration", "start": 0},
            "col_groups": col_groups,
            "cell_field": "rate",
            "constants": {"band": 1, "uw_class": "S"},
            "header_rows_to_skip": header_rows_to_skip,
        },
    }


def _make_mock_rows(durations: list[int], male_rates: list[list[float]], female_rates: list[list[float]]) -> list[dict]:
    """Build MCP-style row dicts: col0=duration, col1..N=male rates, col(N+1)..=female rates."""
    rows = []
    for i, dur in enumerate(durations):
        row = {"Duration": dur}
        for j, r in enumerate(male_rates[i]):
            row[f"col_{j + 1}"] = r
        offset = len(male_rates[i])
        for j, r in enumerate(female_rates[i]):
            row[f"col_{offset + j + 1}"] = r
        rows.append(row)
    return rows


# ---------------------------------------------------------------------------
# Unit 2 tests: matrix pivot
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_matrix_pivot_3x2x2_produces_12_atoms():
    """3 durations × (2 male cols + 2 female cols) = 12 atoms."""
    from src.agent.nodes.extract import _extract_matrix_pivot

    rows = _make_mock_rows(
        durations=[1, 2, 3],
        male_rates=[[0.001, 0.002], [0.003, 0.004], [0.005, 0.006]],
        female_rates=[[0.011, 0.012], [0.013, 0.014], [0.015, 0.016]],
    )
    mock_tool = _make_read_excel_mock(rows)
    doc_ref = _make_doc_ref()
    plan = _matrix_plan()

    atoms, records = await _extract_matrix_pivot(
        mock_tool, doc_ref, plan, plan_rate_id="2027IA", plan_rate_type="PM"
    )

    assert len(atoms) == 12
    assert all(a.rate is not None for a in atoms)
    assert all(a.duration is not None for a in atoms)


@pytest.mark.asyncio
async def test_matrix_pivot_correct_age_gender_duration():
    """Spot-check field values on specific atoms."""
    from src.agent.nodes.extract import _extract_matrix_pivot

    rows = _make_mock_rows(
        durations=[1, 2],
        male_rates=[[0.001, 0.002], [0.003, 0.004]],
        female_rates=[[0.011, 0.012], [0.013, 0.014]],
    )
    mock_tool = _make_read_excel_mock(rows)
    doc_ref = _make_doc_ref()
    plan = _matrix_plan()

    atoms, _ = await _extract_matrix_pivot(mock_tool, doc_ref, plan, plan_rate_id="2027IA", plan_rate_type="PM")

    by_key = {(a.duration, a.age, a.gender): a for a in atoms}

    assert by_key[(1, 40, "Male")].rate == pytest.approx(0.001)
    assert by_key[(1, 41, "Male")].rate == pytest.approx(0.002)
    assert by_key[(1, 40, "Female")].rate == pytest.approx(0.011)
    assert by_key[(2, 40, "Male")].rate == pytest.approx(0.003)


@pytest.mark.asyncio
async def test_matrix_pivot_skips_header_text_rows():
    """Rows where duration column contains text (not int) are skipped."""
    from src.agent.nodes.extract import _extract_matrix_pivot

    rows = [
        {"Duration": "Duration", "col_1": "Male Age 40", "col_2": "Male Age 41", "col_3": "Female Age 40", "col_4": "Female Age 41"},
        {"Duration": 1, "col_1": 0.001, "col_2": 0.002, "col_3": 0.011, "col_4": 0.012},
    ]
    mock_tool = _make_read_excel_mock(rows)
    doc_ref = _make_doc_ref()
    plan = _matrix_plan()

    atoms, _ = await _extract_matrix_pivot(mock_tool, doc_ref, plan)

    assert len(atoms) == 4  # only row with duration=1 contributes
    assert all(a.duration == 1 for a in atoms)


@pytest.mark.asyncio
async def test_matrix_pivot_null_rate_cells_emit_zero():
    """Cells with None or non-numeric rate values produce rate=0.0 (upper-triangle zeros)."""
    from src.agent.nodes.extract import _extract_matrix_pivot

    rows = [
        {"Duration": 1, "col_1": None, "col_2": 0.002, "col_3": "n/a", "col_4": 0.012},
    ]
    mock_tool = _make_read_excel_mock(rows)
    doc_ref = _make_doc_ref()
    plan = _matrix_plan()

    atoms, _ = await _extract_matrix_pivot(mock_tool, doc_ref, plan)

    assert len(atoms) == 4  # all cells produce atoms; None and "n/a" → rate=0.0
    by_key = {(a.age, a.gender): a for a in atoms}
    assert by_key[(40, "Male")].rate == pytest.approx(0.0)    # col_1 None → 0.0
    assert by_key[(41, "Male")].rate == pytest.approx(0.002)  # col_2
    assert by_key[(40, "Female")].rate == pytest.approx(0.0)  # col_3 "n/a" → 0.0
    assert by_key[(41, "Female")].rate == pytest.approx(0.012) # col_4


@pytest.mark.asyncio
async def test_matrix_pivot_single_col_group():
    """Single col_group (male only) produces half the atoms."""
    from src.agent.nodes.extract import _extract_matrix_pivot

    rows = [
        {"Duration": 1, "col_1": 0.001, "col_2": 0.002},
        {"Duration": 2, "col_1": 0.003, "col_2": 0.004},
    ]
    mock_tool = _make_read_excel_mock(rows)
    doc_ref = _make_doc_ref()
    plan = _matrix_plan(
        col_groups=[{"start": 1, "end": 2, "field": "age", "age_start": 40, "constants": {"gender": "Male"}}]
    )

    atoms, _ = await _extract_matrix_pivot(mock_tool, doc_ref, plan)

    assert len(atoms) == 4
    assert all(a.gender == "Male" for a in atoms)


@pytest.mark.asyncio
async def test_matrix_pivot_constants_applied():
    """Plan-level constants (band, uw_class, rate_id, rate_type) are applied to all atoms."""
    from src.agent.nodes.extract import _extract_matrix_pivot

    rows = [{"Duration": 1, "col_1": 0.001, "col_2": 0.002}]
    mock_tool = _make_read_excel_mock(rows)
    doc_ref = _make_doc_ref()
    plan = _matrix_plan(
        col_groups=[{"start": 1, "end": 2, "field": "age", "age_start": 40, "constants": {"gender": "Male"}}]
    )

    atoms, _ = await _extract_matrix_pivot(mock_tool, doc_ref, plan, plan_rate_id="2027IA", plan_rate_type="PM")

    for a in atoms:
        assert a.rate_id == "2027IA"
        assert a.rate_type == "PM"
        assert a.band == 1
        assert a.uw_class == "S"


# ---------------------------------------------------------------------------
# Unit 5 tests: header-row guard in flat extraction
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_flat_extraction_guard_skips_null_rate():
    """Row with age=40, rate=None is skipped in flat extraction."""
    from src.agent.nodes.extract import _extract_excel_table
    from src.cir.schema import SchemaType

    rows = [
        {"Age": 40, "Rate": None},
        {"Age": 41, "Rate": 0.001},
    ]
    mock_tool = _make_read_excel_mock(rows)
    doc_ref = _make_doc_ref("Rates")

    table_plan = {
        "table_id": 0,
        "doc_id": "doc1",
        "sheet_name": "Rates",
        "rate_id": "X",
        "rate_type": "Y",
    }
    col_assignments = {"0": "age", "1": "rate"}

    atoms, _ = await _extract_excel_table(
        mock_tool, doc_ref, table_plan,
        col_assignments, SchemaType.AGE_DURATION,
        plan_rate_id="X", plan_rate_type="Y",
    )

    assert len(atoms) == 1
    assert atoms[0].age == 41


@pytest.mark.asyncio
async def test_flat_extraction_guard_skips_text_age():
    """Row with age='Age[x]', rate='q x+0' is skipped."""
    from src.agent.nodes.extract import _extract_excel_table
    from src.cir.schema import SchemaType

    rows = [
        {"Age": "Age[x]", "Rate": "q x+0"},
        {"Age": 40, "Rate": 0.001},
    ]
    mock_tool = _make_read_excel_mock(rows)
    doc_ref = _make_doc_ref("Rates")
    table_plan = {"table_id": 0, "doc_id": "doc1", "sheet_name": "Rates"}
    col_assignments = {"0": "age", "1": "rate"}

    atoms, _ = await _extract_excel_table(
        mock_tool, doc_ref, table_plan,
        col_assignments, SchemaType.AGE_DURATION,
    )

    assert len(atoms) == 1
    assert atoms[0].rate == pytest.approx(0.001)


@pytest.mark.asyncio
async def test_flat_extraction_guard_passes_valid_row():
    """Row with age=40, rate=0.001 is kept."""
    from src.agent.nodes.extract import _extract_excel_table
    from src.cir.schema import SchemaType

    rows = [{"Age": 40, "Rate": 0.001}]
    mock_tool = _make_read_excel_mock(rows)
    doc_ref = _make_doc_ref("Rates")
    table_plan = {"table_id": 0, "doc_id": "doc1", "sheet_name": "Rates"}
    col_assignments = {"0": "age", "1": "rate"}

    atoms, _ = await _extract_excel_table(
        mock_tool, doc_ref, table_plan,
        col_assignments, SchemaType.AGE_DURATION,
    )

    assert len(atoms) == 1
    assert atoms[0].age == 40


@pytest.mark.asyncio
async def test_flat_extraction_guard_skips_both_null():
    """Row with age=None, rate=None is skipped."""
    from src.agent.nodes.extract import _extract_excel_table
    from src.cir.schema import SchemaType

    rows = [{"Age": None, "Rate": None}]
    mock_tool = _make_read_excel_mock(rows)
    doc_ref = _make_doc_ref("Rates")
    table_plan = {"table_id": 0, "doc_id": "doc1", "sheet_name": "Rates"}
    col_assignments = {"0": "age", "1": "rate"}

    atoms, _ = await _extract_excel_table(
        mock_tool, doc_ref, table_plan,
        col_assignments, SchemaType.AGE_DURATION,
    )

    assert len(atoms) == 0
