"""Tests for the extended PDF parser (Phase 1 Unit 2)."""

import logging

import pytest

from src.parser.pdf_parser import _parse_raw, _parse_table, stitch_tables


# ---------------------------------------------------------------------------
# Fixture helpers
# ---------------------------------------------------------------------------

def _make_cell(text: str, row: int, col: int, bbox=None, page=None) -> dict:
    """Build a minimal opendataloader_pdf cell dict."""
    cell: dict = {
        "column number": col,
        "row span": 1,
        "column span": 1,
        "kids": [{"content": text}],
    }
    if bbox is not None:
        cell["bounding box"] = bbox
    if page is not None:
        cell["page number"] = page
    return cell


def _make_table_element(
    table_id,
    rows_data: list[list[dict]],
    *,
    previous_table_id=None,
    next_table_id=None,
) -> dict:
    """
    Build a minimal opendataloader_pdf table element.

    ``rows_data`` is a list of rows; each row is a list of cell dicts
    as produced by ``_make_cell``.
    """
    n_rows = len(rows_data)
    n_cols = max((len(r) for r in rows_data), default=0)
    rows = []
    for r_idx, cells in enumerate(rows_data):
        rows.append({"row number": r_idx + 1, "cells": cells})
    element = {
        "type": "table",
        "id": table_id,
        "number of rows": n_rows,
        "number of columns": n_cols,
        "rows": rows,
        "page number": 1,
    }
    if previous_table_id is not None:
        element["previous table id"] = previous_table_id
    if next_table_id is not None:
        element["next table id"] = next_table_id
    return element


def _make_raw_doc(*table_elements) -> dict:
    """Wrap table elements in a minimal opendataloader_pdf document dict."""
    return {
        "number of pages": 2,
        "author": "Test Author",
        "title": "Test Document",
        "creation date": "2024-01-01",
        "modification date": "2024-01-02",
        "kids": list(table_elements),
    }


# ---------------------------------------------------------------------------
# Test 1: Happy path — bbox presence
# ---------------------------------------------------------------------------

def test_bbox_present_on_cells():
    """
    When cells carry 'bounding box' and 'page number' in the raw JSON,
    every cell_data entry must have 'bbox' as a list of 4 floats and
    'page' as an int.
    """
    bbox_val = [10.0, 20.0, 110.0, 35.0]
    header_cells = [
        _make_cell("Age", 1, 1, bbox=[0.0, 0.0, 50.0, 15.0], page=1),
        _make_cell("Rate", 1, 2, bbox=[50.0, 0.0, 100.0, 15.0], page=1),
    ]
    data_cells = [
        _make_cell("25", 2, 1, bbox=bbox_val, page=1),
        _make_cell("0.05", 2, 2, bbox=[50.0, 20.0, 100.0, 35.0], page=1),
    ]
    element = _make_table_element("T1", [header_cells, data_cells])

    result = _parse_table(element, bbox_mode=True)

    # cell_data has only data rows (not header row)
    assert len(result["cell_data"]) == 1, "Expected 1 data row"
    row0 = result["cell_data"][0]
    assert len(row0) == 2, "Expected 2 cells in data row"

    for cell_dict in row0:
        assert "bbox" in cell_dict, "'bbox' key missing from cell dict"
        assert "page" in cell_dict, "'page' key missing from cell dict"
        assert isinstance(cell_dict["bbox"], list), "'bbox' should be a list"
        assert len(cell_dict["bbox"]) == 4, "'bbox' should have 4 elements"
        assert all(isinstance(v, float) for v in cell_dict["bbox"]), \
            "All bbox values should be floats"
        assert isinstance(cell_dict["page"], int), "'page' should be an int"


# ---------------------------------------------------------------------------
# Test 2: Happy path — multi-page stitching
# ---------------------------------------------------------------------------

def test_stitch_tables_merges_chain():
    """
    stitch_tables should merge a two-table chain into one table and
    deduplicate the header row that appears at the top of the
    continuation page.
    """
    header_cells = [
        _make_cell("Age", 1, 1),
        _make_cell("Rate", 1, 2),
    ]
    data_cells_p1 = [
        _make_cell("25", 2, 1),
        _make_cell("0.05", 2, 2),
    ]
    # Second table starts with a repeated header, then real data
    repeated_header = [
        _make_cell("Age", 1, 1),
        _make_cell("Rate", 1, 2),
    ]
    data_cells_p2 = [
        _make_cell("30", 2, 1),
        _make_cell("0.07", 2, 2),
    ]

    table1_el = _make_table_element(
        "T1",
        [header_cells, data_cells_p1],
        next_table_id="T2",
    )
    table2_el = _make_table_element(
        "T2",
        [repeated_header, data_cells_p2],
        previous_table_id="T1",
    )

    parsed_table1 = _parse_table(table1_el, bbox_mode=False)
    parsed_table2 = _parse_table(table2_el, bbox_mode=False)

    # Manually set chain fields that come from the element (already parsed above)
    parsed_table1["next_table_id"] = "T2"
    parsed_table2["previous_table_id"] = "T1"
    parsed_table2["next_table_id"] = None

    stitched = stitch_tables([parsed_table1, parsed_table2])

    assert len(stitched) == 1, "Expected a single merged table"
    merged = stitched[0]

    # Headers from root table should be preserved
    assert merged["headers"] == ["Age", "Rate"]

    # The repeated header row from table2 should be dropped;
    # we should have 2 data rows total (one from each page)
    assert len(merged["data"]) == 2, (
        f"Expected 2 data rows after dedup, got {len(merged['data'])}"
    )
    assert merged["data"][0] == ["25", "0.05"]
    assert merged["data"][1] == ["30", "0.07"]


# ---------------------------------------------------------------------------
# Test 3: Edge case — missing bbox produces None without raising
# ---------------------------------------------------------------------------

def test_missing_bbox_produces_none():
    """
    A cell with no 'bounding box' key in raw JSON must produce
    'bbox': None (and 'page': None) in the cell dict without raising.
    """
    header_cells = [_make_cell("Col A", 1, 1)]  # no bbox
    data_cells = [_make_cell("Value", 2, 1)]     # no bbox

    element = _make_table_element("T_nobbox", [header_cells, data_cells])

    result = _parse_table(element, bbox_mode=True)

    assert result["cell_data"], "Expected at least one data row"
    cell = result["cell_data"][0][0]
    assert cell["bbox"] is None, "Missing 'bounding box' should produce bbox=None"
    assert cell["page"] is None, "Missing 'page number' should produce page=None"


# ---------------------------------------------------------------------------
# Test 4: Edge case — stitch_tables with no chains returns original list
# ---------------------------------------------------------------------------

def test_stitch_tables_no_chain_returns_original():
    """
    stitch_tables with tables that have no next_table_id should return
    the original list object unchanged (identity check).
    """
    table1 = {
        "id": "A",
        "rows": 2,
        "columns": 2,
        "headers": ["X", "Y"],
        "data": [["1", "2"]],
        "cell_data": [],
        "previous_table_id": None,
        "next_table_id": None,
    }
    table2 = {
        "id": "B",
        "rows": 2,
        "columns": 2,
        "headers": ["P", "Q"],
        "data": [["a", "b"]],
        "cell_data": [],
        "previous_table_id": None,
        "next_table_id": None,
    }
    original = [table1, table2]
    result = stitch_tables(original)

    assert result is original, (
        "stitch_tables with no chains should return the original list unchanged"
    )


# ---------------------------------------------------------------------------
# Test 5: Error path — malformed JSON does not raise; logs warning
# ---------------------------------------------------------------------------

def test_malformed_json_no_unhandled_exception(caplog):
    """
    Parsing a dict with missing/unexpected structure must not raise.
    It should return a partial (possibly empty) result and log a warning.
    """
    malformed = {
        "number of pages": 1,
        "kids": "NOT_A_LIST",  # should be a list, this is intentionally wrong
    }

    with caplog.at_level(logging.WARNING, logger="src.parser.pdf_parser"):
        result = _parse_raw(malformed, source_file="bad.pdf")

    # Must not raise — result is a dict
    assert isinstance(result, dict)
    # Should return empty pages (no parseable elements)
    assert result["pages"] == []
    # A warning must have been emitted
    assert any("warning" in r.levelname.lower() or r.levelno >= logging.WARNING
               for r in caplog.records), "Expected at least one WARNING log record"
