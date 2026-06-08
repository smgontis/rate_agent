"""
Provenance Sidecar — per-rate-atom source location records.

For every RateAtom produced during extraction a ProvenanceRecord is built
linking the atom back to its exact origin in the source document:

  PDF   → page number, bounding-box coordinates, confidence score
  Excel → sheet name, cell reference (e.g. "C14"), ±2 surrounding mini-table

ProvenanceSidecar is a plain dict keyed by provenance_id (UUID string).
It is stored in agent state so the frontend's useFrontendTool
"requestSourcePreview" call can look up a record in O(1).
"""

from __future__ import annotations

import uuid
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# ProvenanceRecord
# ---------------------------------------------------------------------------


class ProvenanceRecord(BaseModel):
    """Source-location record for a single RateAtom."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source_type: Literal["pdf", "excel"]
    source_file: str
    confidence: float = 1.0

    # PDF fields
    page: Optional[int] = None
    bbox: Optional[list[float]] = None   # [x1, y1, x2, y2] in points

    # Excel fields
    sheet: Optional[str] = None
    cell_ref: Optional[str] = None       # e.g. "C14"
    # ±2 rows × ±2 cols surrounding the source cell; shape is (≤5) × (≤5)
    surrounding_range: Optional[list[list[Any]]] = None


# ---------------------------------------------------------------------------
# ProvenanceSidecar type alias
# ---------------------------------------------------------------------------

# Maps provenance_id → ProvenanceRecord.
ProvenanceSidecar = dict[str, ProvenanceRecord]


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------


def build_pdf_record(
    *,
    source_file: str,
    cell_dict: dict[str, Any],
    confidence: float = 1.0,
) -> ProvenanceRecord:
    """
    Build a ProvenanceRecord from a parsed PDF cell dict.

    The cell dict is the enriched output of ``_parse_table()`` in
    ``src.parser.pdf_parser``; it carries optional ``"bbox"`` and ``"page"``
    keys added by the Unit 2 extension.

    If ``bbox`` or ``page`` are absent or None the record is still created
    with those fields as None — the frontend renders a graceful degradation
    message ("Source reference unavailable for this cell") rather than
    failing.
    """
    return ProvenanceRecord(
        source_type="pdf",
        source_file=source_file,
        confidence=confidence,
        page=cell_dict.get("page"),
        bbox=cell_dict.get("bbox"),
    )


def build_excel_record(
    *,
    source_file: str,
    sheet: str,
    cell_ref: str,
    sheet_data: list[list[Any]],
    confidence: float = 1.0,
) -> ProvenanceRecord:
    """
    Build a ProvenanceRecord from an Excel cell location.

    Parameters
    ----------
    source_file:
        Name of the source Excel file.
    sheet:
        Sheet name where the cell lives.
    cell_ref:
        Excel-style reference, e.g. ``"C14"``.
    sheet_data:
        Full sheet as a list-of-rows (list[list[Any]]), row-major, 0-indexed.
        Used to extract the ±2 surrounding mini-table.
    confidence:
        Extraction confidence for this cell (0.0 – 1.0).
    """
    row_idx, col_idx = _parse_cell_ref(cell_ref)
    surrounding = _extract_surrounding(sheet_data, row_idx, col_idx, radius=2)
    return ProvenanceRecord(
        source_type="excel",
        source_file=source_file,
        confidence=confidence,
        sheet=sheet,
        cell_ref=cell_ref,
        surrounding_range=surrounding,
    )


def build_sidecar_from_pdf_doc(
    parsed_doc: dict[str, Any],
    rate_atoms_cells: list[dict[str, Any]],
    *,
    source_file: str,
    confidence: float = 1.0,
) -> tuple[ProvenanceSidecar, list[str]]:
    """
    Build a complete ProvenanceSidecar for a set of rate atoms extracted from
    a parsed PDF document.

    Parameters
    ----------
    parsed_doc:
        The structured output of ``_parse_raw`` / ``parse_pdf``.  Used only
        for context; the actual cell data comes from ``rate_atoms_cells``.
    rate_atoms_cells:
        Ordered list of cell dicts (one per RateAtom), each being a dict from
        the parser's ``cell_data`` grid with optional ``"bbox"`` / ``"page"``
        keys.
    source_file:
        Original source filename.
    confidence:
        Global confidence score for this document (passed through to every
        record).  Individual per-cell scores can be set post-hoc if needed.

    Returns
    -------
    (sidecar, provenance_ids)
        ``sidecar``        — dict mapping each provenance_id → ProvenanceRecord
        ``provenance_ids`` — ordered list of IDs, one per atom in the same
                            order as ``rate_atoms_cells``.
    """
    sidecar: ProvenanceSidecar = {}
    ids: list[str] = []

    for cell_dict in rate_atoms_cells:
        record = build_pdf_record(
            source_file=source_file,
            cell_dict=cell_dict,
            confidence=confidence,
        )
        sidecar[record.id] = record
        ids.append(record.id)

    return sidecar, ids


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _parse_cell_ref(cell_ref: str) -> tuple[int, int]:
    """
    Convert an Excel-style cell reference to a 0-indexed (row, col) tuple.

    Examples
    --------
    >>> _parse_cell_ref("A1")
    (0, 0)
    >>> _parse_cell_ref("C14")
    (13, 2)
    """
    col_str = ""
    row_str = ""
    for ch in cell_ref.upper():
        if ch.isalpha():
            col_str += ch
        else:
            row_str += ch

    col_idx = 0
    for ch in col_str:
        col_idx = col_idx * 26 + (ord(ch) - ord("A") + 1)
    col_idx -= 1  # convert to 0-indexed

    row_idx = int(row_str) - 1  # convert to 0-indexed
    return row_idx, col_idx


def _extract_surrounding(
    sheet_data: list[list[Any]],
    row_idx: int,
    col_idx: int,
    radius: int = 2,
) -> list[list[Any]]:
    """
    Extract a (2*radius+1) × (2*radius+1) sub-grid around (row_idx, col_idx),
    clamped to the available sheet dimensions.

    Returns an empty list if ``sheet_data`` is empty.
    """
    if not sheet_data:
        return []

    n_rows = len(sheet_data)
    n_cols = max(len(r) for r in sheet_data) if sheet_data else 0

    r_start = max(0, row_idx - radius)
    r_end   = min(n_rows, row_idx + radius + 1)
    c_start = max(0, col_idx - radius)
    c_end   = min(n_cols, col_idx + radius + 1)

    result = []
    for r in range(r_start, r_end):
        row = sheet_data[r]
        result.append([row[c] if c < len(row) else None for c in range(c_start, c_end)])

    return result
