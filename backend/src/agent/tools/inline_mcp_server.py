"""
Inline MCP server — PDF and Excel tools running in-process.

Replaces the Lambda MCP endpoint and Docker MCP containers.
Tools are identical in name/signature to the Lambda server so plan.py
and extract.py require no changes.

PDF tools read from the in-process cache populated by ingest_node.
Excel tools read from local file paths cached by ingest_node.
S3 mcp-cache writes are NOT used — parsed data lives only in memory.

The server runs as a FastMCP HTTP server on localhost:{INLINE_MCP_PORT}
inside a background asyncio task, started during FastAPI lifespan.
"""

from __future__ import annotations

import asyncio
import logging
import threading
from pathlib import Path

from fastmcp import FastMCP

logger = logging.getLogger(__name__)

mcp = FastMCP("inline-mcp")

# In-process cache: doc_id → parsed tables dict
# Populated by ingest_node calling store_pdf_cache() before plan/extract run.
_PDF_CACHE: dict[str, dict] = {}
_EXCEL_CACHE: dict[str, str] = {}  # s3_key → local file path


# ---------------------------------------------------------------------------
# Cache management (called by ingest_node, not by LLM tools)
# ---------------------------------------------------------------------------

def store_pdf_cache(doc_id: str, tables: list[dict], total_pages: int) -> None:
    """Store parsed PDF data in in-process cache for MCP tool access."""
    _PDF_CACHE[doc_id] = {"tables": tables, "total_pages": total_pages}


def store_excel_cache(s3_key: str, local_path: str) -> None:
    """Store Excel file local path in in-process cache for MCP tool access."""
    _EXCEL_CACHE[s3_key] = local_path


# ---------------------------------------------------------------------------
# Inline Python helpers (also used directly by ingest_node)
# ---------------------------------------------------------------------------

def get_workbook_metadata_inline(local_path: str) -> dict:
    """Return sheet names and row/column counts for a local Excel file."""
    try:
        import openpyxl
        wb = openpyxl.load_workbook(local_path, read_only=True, data_only=True)
        sheets = [
            {"name": name, "rows": wb[name].max_row, "cols": wb[name].max_column}
            for name in wb.sheetnames
        ]
        wb.close()
        return {"filename": Path(local_path).name, "sheets": sheets}
    except Exception as exc:
        return {"isError": True, "content": str(exc)}


def read_data_from_excel_inline(
    local_path: str,
    sheet_name: str,
    start_row: int = 1,
    end_row: int | None = None,
) -> list[dict]:
    """Read rows from an Excel sheet. Returns list of row dicts keyed by header."""
    try:
        import openpyxl
        wb = openpyxl.load_workbook(local_path, read_only=True, data_only=True)
        if sheet_name not in wb.sheetnames:
            return [{"isError": True, "content": f"Sheet not found: {sheet_name}"}]
        ws = wb[sheet_name]
        all_rows = list(ws.iter_rows(values_only=True))
        wb.close()
        if not all_rows:
            return []
        headers = [
            str(h) if h is not None else f"col_{i}"
            for i, h in enumerate(all_rows[0])
        ]
        data_rows = all_rows[1:][start_row - 1: end_row]
        return [dict(zip(headers, row)) for row in data_rows]
    except Exception as exc:
        return [{"isError": True, "content": str(exc)}]


def get_merged_cells_inline(local_path: str, sheet_name: str) -> list[str]:
    """Return list of merged cell range strings for a sheet."""
    try:
        import openpyxl
        wb = openpyxl.load_workbook(local_path, data_only=True)
        if sheet_name not in wb.sheetnames:
            return []
        result = [str(r) for r in wb[sheet_name].merged_cells.ranges]
        wb.close()
        return result
    except Exception as exc:
        return [f"isError: {exc}"]


# ---------------------------------------------------------------------------
# MCP tools — PDF (cache-based, keyed by doc_id from ingest_node)
# ---------------------------------------------------------------------------

@mcp.tool()
def list_tables(doc_id: str, session_id: str = "") -> list[dict]:
    """List all tables in a parsed PDF document."""
    entry = _PDF_CACHE.get(doc_id)
    if not entry:
        return [{"isError": True, "content": f"doc_id not found in cache: {doc_id}"}]
    return [
        {
            "table_id": idx,
            "page": t.get("page_number"),
            "row_count": t.get("rows", 0),
            "col_count": t.get("columns", 0),
            "inferred_title": " | ".join(
                h for h in t.get("headers", []) if h and str(h).strip()
            )[:80] or f"Table on page {t.get('page_number', '?')}",
        }
        for idx, t in enumerate(entry["tables"])
    ]


@mcp.tool()
def get_table_headers(doc_id: str, table_id: int, session_id: str = "") -> list[dict]:
    """Get column headers for a specific PDF table."""
    entry = _PDF_CACHE.get(doc_id)
    if not entry:
        return [{"isError": True, "content": f"doc_id not found: {doc_id}"}]
    tables = entry["tables"]
    if table_id < 0 or table_id >= len(tables):
        return [{"isError": True, "content": f"Invalid table_id: {table_id}"}]
    headers = tables[table_id].get("headers", [])
    return [{"col_index": i, "value": v} for i, v in enumerate(headers)]


@mcp.tool()
def get_table_rows(
    doc_id: str,
    table_id: int,
    session_id: str = "",
    offset: int = 0,
    limit: int = 50,
) -> dict:
    """Get paginated data rows from a PDF table."""
    entry = _PDF_CACHE.get(doc_id)
    if not entry:
        return {"isError": True, "content": f"doc_id not found: {doc_id}"}
    tables = entry["tables"]
    if table_id < 0 or table_id >= len(tables):
        return {"isError": True, "content": f"Invalid table_id: {table_id}"}
    table = tables[table_id]
    data = table.get("data", [])
    total = len(data)
    rows_slice = data[offset: offset + limit]
    rows = [
        {
            "row_index": offset + i,
            "cells": [{"col_index": j, "value": v} for j, v in enumerate(row)],
        }
        for i, row in enumerate(rows_slice)
    ]
    return {
        "table_id": table_id,
        "total_rows": total,
        "offset": offset,
        "returned": len(rows),
        "rows": rows,
    }


@mcp.tool()
def get_table_metadata(doc_id: str, table_id: int, session_id: str = "") -> dict:
    """Get metadata for a specific PDF table."""
    entry = _PDF_CACHE.get(doc_id)
    if not entry:
        return {"isError": True, "content": f"doc_id not found: {doc_id}"}
    tables = entry["tables"]
    if table_id < 0 or table_id >= len(tables):
        return {"isError": True, "content": f"Invalid table_id: {table_id}"}
    t = tables[table_id]
    return {
        "table_id": table_id,
        "page": t.get("page_number"),
        "row_count": t.get("rows", 0),
        "col_count": t.get("columns", 0),
        "inferred_title": " | ".join(h for h in t.get("headers", []) if h),
    }


@mcp.tool()
def search_tables(doc_id: str, query: str, session_id: str = "") -> list[dict]:
    """Search PDF tables by keyword in headers and data."""
    entry = _PDF_CACHE.get(doc_id)
    if not entry:
        return [{"isError": True, "content": f"doc_id not found: {doc_id}"}]
    q = query.lower()
    results = []
    for idx, table in enumerate(entry["tables"]):
        for h in table.get("headers", []):
            if q in str(h).lower():
                results.append({
                    "table_id": idx,
                    "page": table.get("page_number"),
                    "match_reason": f"header: {h}",
                })
                break
        else:
            for row in table.get("data", [])[:20]:
                for cell in row:
                    if q in str(cell).lower():
                        results.append({
                            "table_id": idx,
                            "page": table.get("page_number"),
                            "match_reason": f"data: {cell}",
                        })
                        break
                else:
                    continue
                break
    return results


# ---------------------------------------------------------------------------
# MCP tools — Excel (local file path via cache, keyed by s3_key)
# ---------------------------------------------------------------------------

@mcp.tool()
def get_workbook_metadata(s3_key: str) -> dict:
    """Return sheet names and row/column counts for an Excel workbook.

    s3_key is used as the lookup key into the local file cache.
    """
    local_path = _EXCEL_CACHE.get(s3_key)
    if not local_path:
        return {"isError": True, "content": f"Excel file not in cache: {s3_key}"}
    return get_workbook_metadata_inline(local_path)


@mcp.tool()
def read_data_from_excel(
    s3_key: str,
    sheet_name: str,
    start_row: int = 1,
    end_row: int | None = None,
) -> list[dict]:
    """Read rows from an Excel sheet."""
    local_path = _EXCEL_CACHE.get(s3_key)
    if not local_path:
        return [{"isError": True, "content": f"Excel file not in cache: {s3_key}"}]
    return read_data_from_excel_inline(local_path, sheet_name, start_row, end_row)


@mcp.tool()
def get_merged_cells(s3_key: str, sheet_name: str) -> list[str]:
    """Return list of merged cell range strings for a sheet."""
    local_path = _EXCEL_CACHE.get(s3_key)
    if not local_path:
        return [f"isError: Excel file not in cache: {s3_key}"]
    return get_merged_cells_inline(local_path, sheet_name)


# ---------------------------------------------------------------------------
# Server lifecycle — called from main.py lifespan
# ---------------------------------------------------------------------------

_server_thread: threading.Thread | None = None
_server_loop: asyncio.AbstractEventLoop | None = None


def start_server(port: int = 5100) -> None:
    """Start the inline MCP server in a background daemon thread.

    Uses a dedicated event loop so it doesn't interfere with FastAPI's loop.
    """
    global _server_thread, _server_loop

    def _run() -> None:
        global _server_loop
        loop = asyncio.new_event_loop()
        _server_loop = loop
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(
                mcp.run_http_async(
                    transport="streamable-http",
                    host="127.0.0.1",
                    port=port,
                    show_banner=False,
                    log_level="warning",
                )
            )
        except Exception:
            logger.exception("Inline MCP server crashed")
        finally:
            loop.close()

    _server_thread = threading.Thread(target=_run, daemon=True, name="inline-mcp")
    _server_thread.start()
    logger.info("Inline MCP server starting on port %d", port)
