"""
pdf-reader-mcp — FastMCP server wrapping opendataloader_pdf.

Gives the LLM table-level tools for reading PDF documents:
  parse_pdf → list_tables → get_table_headers / get_table_rows / get_table_metadata
  search_tables (keyword search across table headers + data)

In-process cache: parsed documents keyed by doc_id (UUID).
"""

from __future__ import annotations

import sys
import uuid
from pathlib import Path
from typing import Any

from fastmcp import FastMCP

# Add the backend src to path so we can import the existing parser
_backend_src = Path(__file__).resolve().parent.parent.parent / "backend" / "src"
if str(_backend_src) not in sys.path:
    sys.path.insert(0, str(_backend_src))

from parser.pdf_parser import parse_pdf as _parse_pdf, stitch_tables

mcp = FastMCP("pdf-reader", instructions="PDF document reader with table-level access")

_cache: dict[str, dict[str, Any]] = {}


def _flatten_tables(parsed: dict) -> list[dict]:
    """Collect all tables across pages, stitch multi-page continuations, add page number."""
    raw_tables = []
    for page in parsed.get("pages", []):
        pnum = page["page_number"]
        for t in page.get("tables", []):
            t["_page"] = pnum
            raw_tables.append(t)
    return stitch_tables(raw_tables)


def _infer_title(table: dict) -> str:
    """Best-effort title from the first header cells."""
    headers = table.get("headers", [])
    non_empty = [h for h in headers if h and str(h).strip()]
    if non_empty:
        return " | ".join(non_empty[:5])
    return f"Table on page {table.get('_page', '?')}"


@mcp.tool()
def parse_pdf(local_path: str) -> dict:
    """Parse a PDF file and cache it. Returns doc_id, page_count, table_count."""
    path = Path(local_path)
    if not path.exists():
        return {"error": f"File not found: {local_path}"}

    doc_id = str(uuid.uuid4())
    parsed = _parse_pdf(str(path), output_dir="/tmp/pdf_mcp_output", bbox_mode=True)
    tables = _flatten_tables(parsed)

    _cache[doc_id] = {
        "parsed": parsed,
        "tables": tables,
        "filename": path.name,
    }

    return {
        "doc_id": doc_id,
        "filename": path.name,
        "page_count": parsed.get("total_pages", 0),
        "table_count": len(tables),
    }


@mcp.tool()
def list_tables(doc_id: str) -> list[dict]:
    """List all tables in a parsed document with summary info."""
    entry = _cache.get(doc_id)
    if not entry:
        return [{"error": f"Unknown doc_id: {doc_id}"}]

    result = []
    for idx, t in enumerate(entry["tables"]):
        result.append({
            "table_id": idx,
            "page": t.get("_page"),
            "row_count": t.get("rows", 0),
            "col_count": t.get("columns", 0),
            "inferred_title": _infer_title(t),
        })
    return result


@mcp.tool()
def get_table_headers(doc_id: str, table_id: int) -> list[dict]:
    """Get column headers for a specific table."""
    entry = _cache.get(doc_id)
    if not entry:
        return [{"error": f"Unknown doc_id: {doc_id}"}]
    if table_id < 0 or table_id >= len(entry["tables"]):
        return [{"error": f"Invalid table_id: {table_id}"}]

    table = entry["tables"][table_id]
    headers = table.get("headers", [])
    cell_data_row0 = table.get("cell_data", [[]])[0] if table.get("cell_data") else []

    result = []
    for col_idx, value in enumerate(headers):
        header_entry: dict[str, Any] = {"col_index": col_idx, "value": value}
        if col_idx < len(cell_data_row0):
            cell = cell_data_row0[col_idx]
            header_entry["bbox"] = cell.get("bbox")
        result.append(header_entry)
    return result


@mcp.tool()
def get_table_rows(doc_id: str, table_id: int, offset: int = 0, limit: int = 50) -> dict:
    """Get paginated data rows from a table. Each cell includes text and bbox."""
    entry = _cache.get(doc_id)
    if not entry:
        return {"error": f"Unknown doc_id: {doc_id}"}
    if table_id < 0 or table_id >= len(entry["tables"]):
        return {"error": f"Invalid table_id: {table_id}"}

    table = entry["tables"][table_id]
    data = table.get("data", [])
    cell_data = table.get("cell_data", [])
    total = len(data)

    rows_slice = data[offset : offset + limit]
    cells_slice = cell_data[offset : offset + limit] if cell_data else []

    rows = []
    for row_idx, text_row in enumerate(rows_slice):
        cell_row = cells_slice[row_idx] if row_idx < len(cells_slice) else []
        cells = []
        for col_idx, value in enumerate(text_row):
            cell: dict[str, Any] = {"col_index": col_idx, "value": value}
            if col_idx < len(cell_row):
                cd = cell_row[col_idx]
                cell["bbox"] = cd.get("bbox")
                cell["page"] = cd.get("page")
            cells.append(cell)
        rows.append({"row_index": offset + row_idx, "cells": cells})

    return {
        "table_id": table_id,
        "total_rows": total,
        "offset": offset,
        "returned": len(rows),
        "rows": rows,
    }


@mcp.tool()
def get_table_metadata(doc_id: str, table_id: int) -> dict:
    """Get metadata for a specific table: page, dimensions, linked tables."""
    entry = _cache.get(doc_id)
    if not entry:
        return {"error": f"Unknown doc_id: {doc_id}"}
    if table_id < 0 or table_id >= len(entry["tables"]):
        return {"error": f"Invalid table_id: {table_id}"}

    table = entry["tables"][table_id]
    return {
        "table_id": table_id,
        "page": table.get("_page"),
        "row_count": table.get("rows", 0),
        "col_count": table.get("columns", 0),
        "inferred_title": _infer_title(table),
        "prev_table_id": table.get("previous_table_id"),
        "next_table_id": table.get("next_table_id"),
    }


@mcp.tool()
def search_tables(doc_id: str, query: str) -> list[dict]:
    """Search tables by keyword in headers and data. Returns matching table_ids with reason."""
    entry = _cache.get(doc_id)
    if not entry:
        return [{"error": f"Unknown doc_id: {doc_id}"}]

    query_lower = query.lower()
    results = []

    for idx, table in enumerate(entry["tables"]):
        reasons = []
        headers = table.get("headers", [])
        for h in headers:
            if query_lower in str(h).lower():
                reasons.append(f"header match: '{h}'")
                break

        if not reasons:
            for row in table.get("data", [])[:20]:
                for cell in row:
                    if query_lower in str(cell).lower():
                        reasons.append(f"data match: '{cell}'")
                        break
                if reasons:
                    break

        if reasons:
            results.append({
                "table_id": idx,
                "page": table.get("_page"),
                "match_reason": reasons[0],
            })

    return results


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=5001)
