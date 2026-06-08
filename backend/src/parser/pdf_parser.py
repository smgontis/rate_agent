"""
PDF structure parser using opendataloader_pdf.
Converts a PDF to JSON then extracts per-page structure:
  headings, paragraphs, lists, tables (with merged-cell support),
  captions (linked to tables/images), headers, footers.

Extended (Phase 1 Unit 2) with:
  - bbox / page capture on every cell
  - multi-page table stitching via stitch_tables()
  - bbox_mode parameter to opt out of bbox capture
"""

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# opendataloader_pdf is only required when actually converting a PDF file;
# tests that exercise the pure-Python helpers do not need it installed.
try:
    import opendataloader_pdf as _odl_pdf
except ImportError:  # pragma: no cover
    _odl_pdf = None  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _text_from_kids(kids: list) -> str:
    """Recursively collect text content from a kids array."""
    parts = []
    for kid in kids:
        if "content" in kid:
            parts.append(kid["content"])
        elif kid.get("kids"):
            parts.append(_text_from_kids(kid["kids"]))
    return " ".join(p for p in parts if p).strip()


def _parse_table(element: dict, *, bbox_mode: bool = True) -> dict:
    """
    Build a structured table dict from a raw table element.
    Handles row/col spans — empty string fills spanned positions.

    When *bbox_mode* is True (default) each cell dict in ``cell_data``
    carries ``"bbox"`` (list[float] | None) and ``"page"`` (int | None)
    sourced from the raw opendataloader_pdf JSON.  When False these keys
    are omitted, saving memory for very large documents.
    """
    n_rows = element.get("number of rows", 0)
    n_cols = element.get("number of columns", 0)

    # Pre-allocate grids — one for text, one for rich cell dicts
    grid: list[list[str]] = [[""] * n_cols for _ in range(n_rows)]
    cell_grid: list[list[dict]] = [[{} for _ in range(n_cols)] for _ in range(n_rows)]

    for row in element.get("rows", []):
        r_idx = row.get("row number", 1) - 1
        for cell in row.get("cells", []):
            c_idx = cell.get("column number", 1) - 1
            row_span = cell.get("row span", 1)
            col_span = cell.get("column span", 1)
            text = _text_from_kids(cell.get("kids", []))

            cell_dict: dict[str, Any] = {"text": text}
            if bbox_mode:
                cell_dict["bbox"] = cell.get("bounding box")
                cell_dict["page"] = cell.get("page number")

            for dr in range(row_span):
                for dc in range(col_span):
                    ri, ci = r_idx + dr, c_idx + dc
                    if 0 <= ri < n_rows and 0 <= ci < n_cols:
                        grid[ri][ci] = text
                        # For spanned cells, carry the same bbox/page
                        cell_grid[ri][ci] = cell_dict

    headers = grid[0] if grid else []
    data_rows = grid[1:] if len(grid) > 1 else []
    cell_data = cell_grid[1:] if len(cell_grid) > 1 else []

    return {
        "id": element.get("id"),
        "rows": n_rows,
        "columns": n_cols,
        "headers": headers,
        "data": data_rows,
        "cell_data": cell_data,
        "previous_table_id": element.get("previous table id"),
        "next_table_id": element.get("next table id"),
    }


def _parse_list(element: dict) -> dict:
    items = []
    for item in element.get("list items", []):
        text = item.get("content", "") or _text_from_kids(item.get("kids", []))
        items.append(text)
    return {
        "style": element.get("numbering style", "unordered"),
        "items": items,
        "previous_list_id": element.get("previous list id"),
        "next_list_id": element.get("next list id"),
    }


def _parse_heading(element: dict) -> dict:
    text = element.get("content", "") or _text_from_kids(element.get("kids", []))
    return {
        "level": element.get("level", ""),
        "heading_level": element.get("heading level"),
        "text": text,
    }


def _parse_caption(element: dict) -> dict:
    return {
        "text": element.get("content", ""),
        "linked_content_id": element.get("linked content id"),
    }


def _parse_header_footer(element: dict) -> str:
    return _text_from_kids(element.get("kids", []))


# ---------------------------------------------------------------------------
# Multi-page table stitching
# ---------------------------------------------------------------------------

def stitch_tables(tables: list[dict]) -> list[dict]:
    """
    Walk the ``next_table_id`` chain and merge continuation tables into
    their root table.

    Algorithm
    ---------
    1. Build an id -> table index lookup.
    2. Identify root tables — those with no ``previous_table_id`` or whose
       ``previous_table_id`` is not found in the set (i.e. the chain head).
    3. For each root, follow the ``next_table_id`` chain, appending each
       continuation's ``data`` rows and ``cell_data`` rows to the root.
    4. Deduplicate repeated header rows: if the first data row of a
       continuation equals the root's ``headers`` list, drop that row before
       merging (continuation PDFs often repeat the column header on every
       page).
    5. Return a new list containing only the merged root tables, in the
       original root order.

    If no table has a ``next_table_id`` the original list is returned
    unchanged (identity, not a copy).
    """
    # Fast-path: nothing to stitch
    if not any(t.get("next_table_id") for t in tables):
        return tables

    by_id: dict[Any, dict] = {}
    for t in tables:
        tid = t.get("id")
        if tid is not None:
            by_id[tid] = t

    all_ids = set(by_id.keys())
    # A root is a table whose previous_table_id is absent or not in our set
    visited: set[Any] = set()
    merged: list[dict] = []

    for t in tables:
        tid = t.get("id")
        prev_id = t.get("previous_table_id")
        is_root = prev_id is None or prev_id not in all_ids

        if not is_root:
            continue
        if tid in visited:
            continue

        # Deep-copy the root so we don't mutate the originals
        root = {k: list(v) if isinstance(v, list) else v for k, v in t.items()}
        visited.add(tid)

        # Follow chain
        next_id = root.get("next_table_id")
        while next_id is not None and next_id in by_id:
            cont = by_id[next_id]
            if next_id in visited:
                break  # guard against cycles
            visited.add(next_id)

            cont_data = list(cont.get("data", []))
            cont_cell_data = list(cont.get("cell_data", []))

            # Deduplicate header row: if first data row text == root headers, drop it
            if cont_data and cont_data[0] == root.get("headers", []):
                cont_data = cont_data[1:]
                cont_cell_data = cont_cell_data[1:] if cont_cell_data else cont_cell_data

            root["data"] = list(root.get("data", [])) + cont_data
            root["cell_data"] = list(root.get("cell_data", [])) + cont_cell_data
            root["rows"] = root.get("rows", 0) + cont.get("rows", 0)

            # Advance chain pointer
            next_id = cont.get("next_table_id")

        # Update chain bookkeeping on root
        root["next_table_id"] = None
        merged.append(root)

    return merged


# ---------------------------------------------------------------------------
# Main parser
# ---------------------------------------------------------------------------

def parse_pdf(pdf_path: str, output_dir: str = "output/", *, bbox_mode: bool = True) -> dict:
    """
    Convert PDF with opendataloader_pdf and parse its page structure.

    Parameters
    ----------
    pdf_path:
        Path to the source PDF.
    output_dir:
        Directory where the intermediate JSON file is written.
    bbox_mode:
        When True (default) each cell dict contains ``"bbox"`` and ``"page"``
        keys from the raw JSON.  Set to False to skip these for memory-
        sensitive workloads on large documents.

    Returns
    -------
    {
      "file": str,
      "total_pages": int,
      "metadata": { author, title, creation_date, modification_date },
      "pages": [
        {
          "page_number": int,
          "has_tables": bool,
          "headings":   [ {"level", "heading_level", "text"} ],
          "paragraphs": [ str ],
          "lists":      [ {"style", "items", "previous_list_id", "next_list_id"} ],
          "tables":     [ {"id", "rows", "columns", "headers", "data",
                           "cell_data", "previous_table_id", "next_table_id"} ],
          "captions":   [ {"text", "linked_content_id"} ],
          "headers":    [ str ],
          "footers":    [ str ],
        }
      ]
    }
    """
    if _odl_pdf is None:  # pragma: no cover
        raise ImportError(
            "opendataloader_pdf is required to call parse_pdf(); "
            "install it or use the JSON-level helpers directly."
        )

    pdf_path = str(Path(pdf_path).resolve())
    os.makedirs(output_dir, exist_ok=True)

    _odl_pdf.convert(
        input_path=[pdf_path],
        output_dir=output_dir,
        format="json",
        quiet=True,
    )

    stem = Path(pdf_path).stem
    json_path = Path(output_dir) / f"{stem}.json"
    with open(json_path, encoding="utf-8") as f:
        raw: dict[str, Any] = json.load(f)

    return _parse_raw(raw, source_file=Path(pdf_path).name, bbox_mode=bbox_mode)


def _parse_raw(raw: dict, *, source_file: str = "", bbox_mode: bool = True) -> dict:
    """
    Parse the opendataloader_pdf JSON dict into the structured output format.

    Separated from ``parse_pdf`` so tests can drive it without a real PDF /
    opendataloader_pdf installation.  Returns partial output and logs a
    warning rather than raising if the raw dict is malformed.
    """
    try:
        metadata = {
            "author": raw.get("author"),
            "title": raw.get("title"),
            "creation_date": raw.get("creation date"),
            "modification_date": raw.get("modification date"),
        }
    except Exception as exc:  # pragma: no cover
        logger.warning("Could not extract metadata from raw PDF JSON: %s", exc)
        metadata = {}

    pages_map: dict[int, dict] = {}

    def _get_page(pnum: int) -> dict:
        if pnum not in pages_map:
            pages_map[pnum] = {
                "page_number": pnum,
                "has_tables": False,
                "headings": [],
                "paragraphs": [],
                "lists": [],
                "tables": [],
                "captions": [],
                "headers": [],
                "footers": [],
            }
        return pages_map[pnum]

    kids = raw.get("kids", [])
    if not isinstance(kids, list):
        logger.warning(
            "parse_raw: expected 'kids' to be a list, got %s — returning empty result",
            type(kids).__name__,
        )
        kids = []

    for element in kids:
        if not isinstance(element, dict):
            logger.warning("parse_raw: skipping non-dict element: %r", element)
            continue

        try:
            pnum = element.get("page number", 0)
            page = _get_page(pnum)
            etype = element.get("type", "")

            if etype == "heading":
                page["headings"].append(_parse_heading(element))

            elif etype == "paragraph":
                text = element.get("content", "")
                if not text:
                    text = _text_from_kids(element.get("kids", []))
                if text and not element.get("hidden text"):
                    page["paragraphs"].append(text)

            elif etype == "list":
                page["lists"].append(_parse_list(element))

            elif etype == "table":
                page["tables"].append(_parse_table(element, bbox_mode=bbox_mode))
                page["has_tables"] = True

            elif etype == "caption":
                page["captions"].append(_parse_caption(element))

            elif etype == "header":
                text = _parse_header_footer(element)
                if text:
                    page["headers"].append(text)

            elif etype == "footer":
                text = _parse_header_footer(element)
                if text:
                    page["footers"].append(text)

            elif etype == "text block":
                text = _text_from_kids(element.get("kids", []))
                if text:
                    page["paragraphs"].append(text)

        except Exception as exc:
            logger.warning("parse_raw: error processing element %r: %s", element, exc)
            continue

    return {
        "file": source_file,
        "total_pages": raw.get("number of pages", len(pages_map)),
        "metadata": metadata,
        "pages": [pages_map[p] for p in sorted(pages_map)],
    }


def parse_pdf_to_file(
    pdf_path: str, output_dir: str = "output/", *, bbox_mode: bool = True
) -> str:
    """Parse PDF and write structured JSON. Returns output file path."""
    result = parse_pdf(pdf_path, output_dir, bbox_mode=bbox_mode)
    out_path = Path(output_dir) / f"{Path(pdf_path).stem}_parsed.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    return str(out_path)


# ---------------------------------------------------------------------------
# CLI / quick preview
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    pdf = sys.argv[1] if len(sys.argv) > 1 else "496_Options Elite 2_2003.pdf"
    out = parse_pdf_to_file(pdf)
    print(f"Saved: {out}")

    with open(out, encoding="utf-8") as f:
        data = json.load(f)

    print(f"\nFile : {data['file']}")
    print(f"Pages: {data['total_pages']}")
    print(f"Meta : {data['metadata']}\n")

    for page in data["pages"][:5]:
        print(f"--- Page {page['page_number']} ---")
        print(f"  Headings  : {len(page['headings'])}")
        print(f"  Paragraphs: {len(page['paragraphs'])}")
        print(f"  Lists     : {len(page['lists'])}")
        print(f"  Tables    : {len(page['tables'])}")
        for i, t in enumerate(page["tables"]):
            print(f"    [{i+1}] {t['rows']}r x {t['columns']}c  headers={t['headers']}")
            if t["data"]:
                print(f"         first row={t['data'][0]}")
        print(f"  Captions  : {[c['text'][:60] for c in page['captions']]}")
        print()
