"""
Standalone integration test for the Lambda MCP endpoint.

Tests the full PDF workflow:
  upload -> parse_pdf -> list_tables -> get_table_headers -> get_table_rows -> search_tables

Run from the backend/ directory so the venv is active:
  cd backend && .venv/Scripts/python ../scripts/test_lambda_mcp.py
  # or with an explicit PDF path:
  cd backend && .venv/Scripts/python ../scripts/test_lambda_mcp.py "C:/path/to/file.pdf"
"""

from __future__ import annotations

import asyncio
import os
import secrets
import sys
from pathlib import Path

import boto3
import httpx
from langchain_mcp_adapters.client import MultiServerMCPClient

# ---------------------------------------------------------------------------
# Config -- read from env with sensible defaults
# ---------------------------------------------------------------------------

BUCKET = os.environ.get("BUCKET_NAME", "gen-ai-dev-team")
LAMBDA_URL = os.environ.get(
    "LAMBDA_MCP_URL",
    "https://nhaxzsj21e.execute-api.us-east-1.amazonaws.com/mcp/",
)
REGION = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")

DEFAULT_PDF = (
    Path(__file__).resolve().parent.parent
    / "Test data"
    / "Navigator 1 2 3 Rate Card 5.3.25.pdf"
)

EXPECTED_TOOLS = {
    "parse_pdf", "list_tables", "get_table_headers",
    "get_table_rows", "get_table_metadata", "search_tables",
    "get_workbook_metadata", "read_data_from_excel", "get_merged_cells",
}

OK = "[OK]"
FAIL = "[FAIL]"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _no_ssl_client(**kwargs) -> httpx.AsyncClient:
    """Disable SSL verification for corporate proxy."""
    kwargs.pop("verify", None)
    return httpx.AsyncClient(verify=False, **kwargs)


def _unwrap(result):
    """FastMCP wraps list returns in {"result": [...]}. Handle both shapes."""
    if isinstance(result, dict) and "result" in result and not result.get("isError"):
        return result["result"]
    return result


def _check_error(result, step: str):
    # Direct dict with isError
    if isinstance(result, dict) and result.get("isError"):
        print(f"  {FAIL} {step} returned isError: {result.get('content')}")
        sys.exit(1)
    # List of dicts with isError
    if isinstance(result, list) and result and isinstance(result[0], dict) and result[0].get("isError"):
        print(f"  {FAIL} {step} returned isError: {result[0].get('content')}")
        sys.exit(1)
    # FastMCP text-envelope: [{"type": "text", "text": "{\"isError\":true,...}"}]
    if isinstance(result, list) and result and isinstance(result[0], dict) and result[0].get("type") == "text":
        import json as _json
        try:
            inner = _json.loads(result[0]["text"])
            if inner.get("isError"):
                print(f"  {FAIL} {step} returned isError: {inner.get('content')}")
                sys.exit(1)
        except (ValueError, KeyError):
            pass


# ---------------------------------------------------------------------------
# Main test
# ---------------------------------------------------------------------------

async def run(pdf_path: Path) -> None:
    session_id = f"test-{secrets.token_hex(4)}"
    s3_key = f"{session_id}/input/{pdf_path.name}"

    # Step 1 -- Upload PDF to S3
    print(f"\nUploading {pdf_path.name} -> s3://{BUCKET}/{s3_key}")
    s3 = boto3.client("s3", region_name=REGION)
    s3.upload_file(str(pdf_path), BUCKET, s3_key)
    print(f"  {OK} Upload complete")

    # Step 2 -- Connect to Lambda MCP and verify tool count
    print(f"\nConnecting to Lambda MCP: {LAMBDA_URL}")
    mcp_config = {
        "combined_mcp": {
            "url": LAMBDA_URL,
            "transport": "streamable_http",
            "httpx_client_factory": _no_ssl_client,
        }
    }
    client = MultiServerMCPClient(mcp_config)
    tools = await client.get_tools()
    tool_names = {t.name for t in tools}
    missing = EXPECTED_TOOLS - tool_names
    if missing:
        print(f"  {FAIL} Missing tools: {missing}")
        sys.exit(1)
    print(f"  {OK} Connected -- {len(tools)} tools: {sorted(tool_names)}")

    def tool(name):
        return next(t for t in tools if t.name == name)

    # Step 3 -- parse_pdf
    print(f"\nCalling parse_pdf(s3_key={s3_key!r}, session_id={session_id!r})")
    result = await tool("parse_pdf").ainvoke({"s3_key": s3_key, "session_id": session_id})
    _check_error(result, "parse_pdf")
    if not isinstance(result, dict) or "doc_id" not in result:
        print(f"  {FAIL} parse_pdf: unexpected result shape: {result}")
        sys.exit(1)
    doc_id = result["doc_id"]
    print(f"  {OK} doc_id={doc_id}  pages={result.get('page_count')}  tables={result.get('table_count')}")

    # Step 4 -- list_tables (reads from S3 cache -- cross-container validation)
    print(f"\nCalling list_tables(doc_id={doc_id!r}, session_id={session_id!r})")
    result = await tool("list_tables").ainvoke({"doc_id": doc_id, "session_id": session_id})
    tables = _unwrap(result)
    _check_error(tables, "list_tables")
    if not tables:
        print(f"  {FAIL} list_tables returned empty list -- S3 cache not written or doc_id mismatch")
        sys.exit(1)
    print(f"  {OK} {len(tables)} tables returned")
    for t in tables[:3]:
        print(f"    table {t.get('table_id')}: page={t.get('page')}  rows={t.get('row_count')}  title={t.get('inferred_title')!r}")

    # Step 5 -- get_table_headers
    print(f"\nCalling get_table_headers(doc_id, table_id=0, session_id)")
    result = await tool("get_table_headers").ainvoke({"doc_id": doc_id, "table_id": 0, "session_id": session_id})
    headers = _unwrap(result)
    _check_error(headers, "get_table_headers")
    print(f"  {OK} {len(headers)} columns -- first 5: {[h.get('value') for h in headers[:5]]}")

    # Step 6 -- get_table_rows
    print(f"\nCalling get_table_rows(doc_id, table_id=0, session_id, limit=5)")
    result = await tool("get_table_rows").ainvoke({"doc_id": doc_id, "table_id": 0, "session_id": session_id, "limit": 5})
    _check_error(result, "get_table_rows")
    returned = result.get("returned", 0) if isinstance(result, dict) else 0
    if returned == 0:
        print(f"  {FAIL} get_table_rows returned 0 rows")
        sys.exit(1)
    print(f"  {OK} {returned} rows returned (of {result.get('total_rows')} total)")

    # Step 7 -- search_tables
    print(f"\nCalling search_tables(doc_id, query='rate', session_id)")
    result = await tool("search_tables").ainvoke({"doc_id": doc_id, "query": "rate", "session_id": session_id})
    matches = _unwrap(result)
    _check_error(matches, "search_tables")
    print(f"  {OK} search_tables OK -- {len(matches)} match(es)")

    print(f"\n{OK} All checks passed -- Lambda MCP integration is working correctly.")
    print(f"  session_id={session_id}  doc_id={doc_id}")


if __name__ == "__main__":
    pdf = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PDF
    if not pdf.exists():
        print(f"PDF not found: {pdf}")
        sys.exit(1)
    asyncio.run(run(pdf))
