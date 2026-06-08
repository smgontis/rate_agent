"""Tests for Provenance Sidecar (Unit 4)."""

import time

from src.provenance.sidecar import (
    ProvenanceRecord,
    ProvenanceSidecar,
    _extract_surrounding,
    _parse_cell_ref,
    build_excel_record,
    build_pdf_record,
    build_sidecar_from_pdf_doc,
)


# ---------------------------------------------------------------------------
# Happy path: PDF record with valid bbox and page
# ---------------------------------------------------------------------------

def test_pdf_record_all_fields_populated():
    """Given a parsed PDF cell with bbox and page, all PDF fields are set."""
    cell = {"text": "0.0694", "bbox": [72.0, 100.5, 144.0, 112.5], "page": 3}
    record = build_pdf_record(source_file="Navigator.pdf", cell_dict=cell, confidence=0.92)

    assert record.source_type == "pdf"
    assert record.source_file == "Navigator.pdf"
    assert record.page == 3
    assert record.bbox == [72.0, 100.5, 144.0, 112.5]
    assert record.confidence == 0.92
    assert record.id  # non-empty UUID string
    # Excel fields must be None for a PDF record
    assert record.sheet is None
    assert record.cell_ref is None
    assert record.surrounding_range is None


# ---------------------------------------------------------------------------
# Happy path: Excel record with surrounding range
# ---------------------------------------------------------------------------

def test_excel_record_surrounding_range():
    """Excel record built from a 10×10 sheet produces a 5×5 surrounding range."""
    sheet_data = [[f"r{r}c{c}" for c in range(10)] for r in range(10)]
    # C14 → row 13, col 2 — but our sheet only has 10 rows, so clamp
    # Use B3 instead: row 2, col 1; ±2 → rows 0-4, cols 0-3 (clamped at 0)
    record = build_excel_record(
        source_file="rates.xlsx",
        sheet="Sheet1",
        cell_ref="B3",
        sheet_data=sheet_data,
        confidence=0.88,
    )

    assert record.source_type == "excel"
    assert record.sheet == "Sheet1"
    assert record.cell_ref == "B3"
    assert record.confidence == 0.88
    # B3 → (row=2, col=1). ±2: rows 0-4, cols 0-3
    assert record.surrounding_range is not None
    assert len(record.surrounding_range) == 5      # rows 0–4
    assert len(record.surrounding_range[0]) == 4   # cols 0–3 (clamped left at 0)
    # PDF fields must be None
    assert record.page is None
    assert record.bbox is None


# ---------------------------------------------------------------------------
# Edge case: cell with bbox=None produces valid record without exception
# ---------------------------------------------------------------------------

def test_pdf_record_missing_bbox():
    """A cell with no bbox key produces a valid record with bbox=None and page=None."""
    cell = {"text": "0.0830"}   # no bbox, no page
    record = build_pdf_record(source_file="Navigator.pdf", cell_dict=cell)

    assert record.source_type == "pdf"
    assert record.bbox is None
    assert record.page is None
    # Record is still valid Pydantic model
    assert record.model_dump()["bbox"] is None


# ---------------------------------------------------------------------------
# Edge case: Excel surrounding range at top-left corner clamps without error
# ---------------------------------------------------------------------------

def test_excel_surrounding_range_top_left_corner():
    """Surrounding range at row 0, col 0 clamps to available rows/cols."""
    sheet_data = [[f"r{r}c{c}" for c in range(5)] for r in range(5)]
    record = build_excel_record(
        source_file="rates.xlsx",
        sheet="Sheet1",
        cell_ref="A1",   # row 0, col 0 — top-left corner
        sheet_data=sheet_data,
    )
    # ±2 clamped at 0,0: rows 0–2, cols 0–2
    assert record.surrounding_range is not None
    assert len(record.surrounding_range) == 3     # rows 0-2
    assert len(record.surrounding_range[0]) == 3  # cols 0-2
    assert record.surrounding_range[0][0] == "r0c0"


def test_excel_surrounding_range_bottom_right_corner():
    """Surrounding range at bottom-right clamps without index error."""
    sheet_data = [[f"r{r}c{c}" for c in range(5)] for r in range(5)]
    record = build_excel_record(
        source_file="rates.xlsx",
        sheet="Sheet1",
        cell_ref="E5",   # row 4, col 4 — bottom-right
        sheet_data=sheet_data,
    )
    # ±2 clamped at edges: rows 2–4, cols 2–4
    assert record.surrounding_range is not None
    assert len(record.surrounding_range) == 3
    assert len(record.surrounding_range[0]) == 3


# ---------------------------------------------------------------------------
# Integration: build full sidecar from a set of rate atom cell dicts
# ---------------------------------------------------------------------------

def test_build_sidecar_from_pdf_doc_coverage():
    """Every atom cell must have a matching provenance_id key in the sidecar."""
    # Simulate 5 cell dicts as produced by the parser for 5 extracted atoms
    cells = [
        {"text": f"0.{i:04d}", "bbox": [float(i), 100.0, float(i + 72), 112.0], "page": 1}
        for i in range(5)
    ]

    sidecar, ids = build_sidecar_from_pdf_doc(
        parsed_doc={},       # not used directly by the builder
        rate_atoms_cells=cells,
        source_file="Navigator.pdf",
        confidence=0.85,
    )

    # One record per atom
    assert len(sidecar) == 5
    assert len(ids) == 5

    # Every returned ID must be a key in the sidecar
    for pid in ids:
        assert pid in sidecar
        assert isinstance(sidecar[pid], ProvenanceRecord)

    # IDs must be unique
    assert len(set(ids)) == 5


# ---------------------------------------------------------------------------
# Integration: sidecar lookup performance (< 5ms for 500-row table)
# ---------------------------------------------------------------------------

def test_sidecar_lookup_performance():
    """requestSourcePreview lookup by provenance_id is O(1) and < 5ms for 500 rows."""
    cells = [
        {"text": f"rate_{i}", "bbox": [float(i), 0.0, float(i + 10), 10.0], "page": i // 50 + 1}
        for i in range(500)
    ]
    sidecar, ids = build_sidecar_from_pdf_doc(
        parsed_doc={},
        rate_atoms_cells=cells,
        source_file="large_table.pdf",
        confidence=0.9,
    )

    # Time 500 individual lookups
    start = time.perf_counter()
    for pid in ids:
        _ = sidecar[pid]
    elapsed_ms = (time.perf_counter() - start) * 1000

    assert elapsed_ms < 5.0, f"500 lookups took {elapsed_ms:.2f}ms (expected < 5ms)"


# ---------------------------------------------------------------------------
# Unit helper: _parse_cell_ref
# ---------------------------------------------------------------------------

def test_parse_cell_ref():
    assert _parse_cell_ref("A1") == (0, 0)
    assert _parse_cell_ref("B1") == (0, 1)
    assert _parse_cell_ref("C14") == (13, 2)
    assert _parse_cell_ref("Z1") == (0, 25)
    assert _parse_cell_ref("AA1") == (0, 26)


# ---------------------------------------------------------------------------
# Unit helper: _extract_surrounding empty sheet guard
# ---------------------------------------------------------------------------

def test_extract_surrounding_empty_sheet():
    assert _extract_surrounding([], 0, 0) == []
