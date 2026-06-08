"""
Combined FastMCP server — PDF (S3-backed cache) + Excel (openpyxl) tools.

S3 layout:
  {session_id}/input/file.pdf               ← uploaded by frontend
  {session_id}/mcp-cache/{doc_id}.json      ← written by parse_pdf, read by query tools
"""

from __future__ import annotations

import hashlib
import json
import os
import uuid
from pathlib import Path
from typing import Any

import boto3
from fastmcp import FastMCP

BUCKET_NAME = os.environ["BUCKET_NAME"]

mcp = FastMCP("combined-mcp", stateless_http=True)

_s3 = boto3.client("s3")


# ---------------------------------------------------------------------------
# S3 helpers
# ---------------------------------------------------------------------------

def _s3_download(s3_key: str) -> Path:
    ext = Path(s3_key).suffix
    name = hashlib.sha256(s3_key.encode()).hexdigest()[:16] + ext
    local = Path("/tmp") / name
    if not local.exists():
        _s3.download_file(BUCKET_NAME, s3_key, str(local))
    return local


def _s3_put_json(key: str, data: Any) -> None:
    _s3.put_object(
        Bucket=BUCKET_NAME,
        Key=key,
        Body=json.dumps(data, ensure_ascii=False).encode(),
        ContentType="application/json",
    )


def _s3_get_json(key: str) -> Any:
    try:
        resp = _s3.get_object(Bucket=BUCKET_NAME, Key=key)
        return json.loads(resp["Body"].read())
    except Exception as exc:
        code = getattr(getattr(exc, "response", None), "get", lambda *a: None)("Error", {}).get("Code", "")
        if code == "NoSuchKey" or "NoSuchKey" in str(exc):
            raise ValueError(f"S3 key not found: {key}")
        raise


# ---------------------------------------------------------------------------
# PDF helpers
# ---------------------------------------------------------------------------

def _flatten_tables(parsed: dict) -> list[dict]:
    from parser.pdf_parser import stitch_tables
    raw_tables = []
    for page in parsed.get("pages", []):
        pnum = page["page_number"]
        for t in page.get("tables", []):
            t["_page"] = pnum
            raw_tables.append(t)
    return stitch_tables(raw_tables)


def _infer_title(table: dict) -> str:
    headers = table.get("headers", [])
    non_empty = [h for h in headers if h and str(h).strip()]
    if non_empty:
        return " | ".join(non_empty[:5])
    return f"Table on page {table.get('_page', '?')}"


def _cache_key(session_id: str, doc_id: str) -> str:
    return f"{session_id}/mcp-cache/{doc_id}.json"


def _load_cache(doc_id: str, session_id: str) -> dict:
    return _s3_get_json(_cache_key(session_id, doc_id))


# ---------------------------------------------------------------------------
# PDF tools
# ---------------------------------------------------------------------------

@mcp.tool()
def parse_pdf(s3_key: str, session_id: str) -> dict:
    """Parse a PDF from S3, store parsed tables in S3 cache. Returns doc_id."""
    try:
        from parser.pdf_parser import parse_pdf as _parse_pdf
        local_path = _s3_download(s3_key)
        doc_id = str(uuid.uuid4())
        parsed = _parse_pdf(str(local_path), output_dir="/tmp/pdf_mcp_output", bbox_mode=True)
        tables = _flatten_tables(parsed)
        cache = {"parsed": parsed, "tables": tables, "filename": Path(s3_key).name}
        _s3_put_json(_cache_key(session_id, doc_id), cache)
        return {"doc_id": doc_id, "filename": Path(s3_key).name,
                "page_count": parsed.get("total_pages", 0), "table_count": len(tables)}
    except Exception as exc:
        return {"isError": True, "content": str(exc)}


@mcp.tool()
def list_tables(doc_id: str, session_id: str) -> list[dict]:
    """List all tables in a parsed document."""
    try:
        entry = _load_cache(doc_id, session_id)
    except ValueError as exc:
        return [{"isError": True, "content": str(exc)}]
    return [{"table_id": idx, "page": t.get("_page"), "row_count": t.get("rows", 0),
             "col_count": t.get("columns", 0), "inferred_title": _infer_title(t)}
            for idx, t in enumerate(entry["tables"])]


@mcp.tool()
def get_table_headers(doc_id: str, table_id: int, session_id: str) -> list[dict]:
    """Get column headers for a specific table."""
    try:
        entry = _load_cache(doc_id, session_id)
    except ValueError as exc:
        return [{"isError": True, "content": str(exc)}]
    tables = entry["tables"]
    if table_id < 0 or table_id >= len(tables):
        return [{"isError": True, "content": f"Invalid table_id: {table_id}"}]
    table = tables[table_id]
    headers = table.get("headers", [])
    cell_data_row0 = table.get("cell_data", [[]])[0] if table.get("cell_data") else []
    result = []
    for col_idx, value in enumerate(headers):
        h: dict[str, Any] = {"col_index": col_idx, "value": value}
        if col_idx < len(cell_data_row0):
            h["bbox"] = cell_data_row0[col_idx].get("bbox")
        result.append(h)
    return result


@mcp.tool()
def get_table_rows(doc_id: str, table_id: int, session_id: str,
                   offset: int = 0, limit: int = 50) -> dict:
    """Get paginated data rows from a table."""
    try:
        entry = _load_cache(doc_id, session_id)
    except ValueError as exc:
        return {"isError": True, "content": str(exc)}
    tables = entry["tables"]
    if table_id < 0 or table_id >= len(tables):
        return {"isError": True, "content": f"Invalid table_id: {table_id}"}
    table = tables[table_id]
    data = table.get("data", [])
    cell_data = table.get("cell_data", [])
    total = len(data)
    rows_slice = data[offset: offset + limit]
    cells_slice = cell_data[offset: offset + limit] if cell_data else []
    rows = []
    for row_idx, text_row in enumerate(rows_slice):
        cell_row = cells_slice[row_idx] if row_idx < len(cells_slice) else []
        cells = []
        for col_idx, value in enumerate(text_row):
            cell: dict[str, Any] = {"col_index": col_idx, "value": value}
            if col_idx < len(cell_row):
                cell["bbox"] = cell_row[col_idx].get("bbox")
                cell["page"] = cell_row[col_idx].get("page")
            cells.append(cell)
        rows.append({"row_index": offset + row_idx, "cells": cells})
    return {"table_id": table_id, "total_rows": total, "offset": offset,
            "returned": len(rows), "rows": rows}


@mcp.tool()
def get_table_metadata(doc_id: str, table_id: int, session_id: str) -> dict:
    """Get metadata for a specific table."""
    try:
        entry = _load_cache(doc_id, session_id)
    except ValueError as exc:
        return {"isError": True, "content": str(exc)}
    tables = entry["tables"]
    if table_id < 0 or table_id >= len(tables):
        return {"isError": True, "content": f"Invalid table_id: {table_id}"}
    table = tables[table_id]
    return {"table_id": table_id, "page": table.get("_page"),
            "row_count": table.get("rows", 0), "col_count": table.get("columns", 0),
            "inferred_title": _infer_title(table),
            "prev_table_id": table.get("previous_table_id"),
            "next_table_id": table.get("next_table_id")}


@mcp.tool()
def search_tables(doc_id: str, query: str, session_id: str) -> list[dict]:
    """Search tables by keyword in headers and data."""
    try:
        entry = _load_cache(doc_id, session_id)
    except ValueError as exc:
        return [{"isError": True, "content": str(exc)}]
    query_lower = query.lower()
    results = []
    for idx, table in enumerate(entry["tables"]):
        reasons = []
        for h in table.get("headers", []):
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
            results.append({"table_id": idx, "page": table.get("_page"), "match_reason": reasons[0]})
    return results


# ---------------------------------------------------------------------------
# Excel tools (openpyxl)
# ---------------------------------------------------------------------------

@mcp.tool()
def get_workbook_metadata(s3_key: str) -> dict:
    """Return sheet names and row/column counts for an Excel workbook from S3."""
    try:
        import openpyxl
        local_path = _s3_download(s3_key)
        wb = openpyxl.load_workbook(str(local_path), read_only=True, data_only=True)
        sheets = [{"name": name, "rows": wb[name].max_row, "cols": wb[name].max_column}
                  for name in wb.sheetnames]
        wb.close()
        return {"filename": Path(s3_key).name, "sheets": sheets}
    except Exception as exc:
        return {"isError": True, "content": str(exc)}


@mcp.tool()
def read_data_from_excel(s3_key: str, sheet_name: str,
                         start_row: int = 1, end_row: int | None = None) -> list[dict]:
    """Read rows from an Excel sheet. Returns list of row dicts keyed by header."""
    try:
        import openpyxl
        local_path = _s3_download(s3_key)
        wb = openpyxl.load_workbook(str(local_path), read_only=True, data_only=True)
        if sheet_name not in wb.sheetnames:
            return [{"isError": True, "content": f"Sheet not found: {sheet_name}"}]
        ws = wb[sheet_name]
        all_rows = list(ws.iter_rows(values_only=True))
        wb.close()
        if not all_rows:
            return []
        headers = [str(h) if h is not None else f"col_{i}" for i, h in enumerate(all_rows[0])]
        data_rows = all_rows[1:][start_row - 1: end_row]
        return [dict(zip(headers, row)) for row in data_rows]
    except Exception as exc:
        return [{"isError": True, "content": str(exc)}]


@mcp.tool()
def get_merged_cells(s3_key: str, sheet_name: str) -> list[str]:
    """Return list of merged cell range strings for a sheet."""
    try:
        import openpyxl
        local_path = _s3_download(s3_key)
        wb = openpyxl.load_workbook(str(local_path), data_only=True)
        if sheet_name not in wb.sheetnames:
            return [f"isError: Sheet not found: {sheet_name}"]
        result = [str(r) for r in wb[sheet_name].merged_cells.ranges]
        wb.close()
        return result
    except Exception as exc:
        return [f"isError: {exc}"]
