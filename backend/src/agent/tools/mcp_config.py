"""
MCP server configuration and tool allowlists.

Defines which MCP tools the agent nodes are permitted to call.

Config strategy (controlled by .env):
- LAMBDA_MCP_URL + USE_INLINE_PDF=true (current dev setup):
    ingest.py  — PDF parsed in-process (Java/opendataloader_pdf locally);
                 Excel via Lambda MCP.
    plan.py    — LLM uses Lambda MCP for all tools (PDF tools call inline
                 cache via doc_id; Excel via Lambda).
- LAMBDA_MCP_URL only (USE_INLINE_PDF=false):
    Both PDF and Excel via Lambda — PDF will fail (no Java on Lambda).
- No LAMBDA_MCP_URL:
    Both PDF and Excel via local Docker servers (:5001, :8017).
"""

from __future__ import annotations

import httpx

from src.config import config

PDF_MCP_URL = config.pdf_mcp_url
EXCEL_MCP_URL = config.excel_mcp_url
EXCEL_FILES_PATH = config.excel_files_path

PDF_TOOL_ALLOWLIST = [
    "parse_pdf",
    "list_tables",
    "get_table_headers",
    "get_table_rows",
    "get_table_metadata",
    "search_tables",
]

EXCEL_TOOL_ALLOWLIST = [
    "get_workbook_metadata",
    "read_data_from_excel",
    "get_merged_cells",
]


def _no_ssl_client(**kwargs) -> httpx.AsyncClient:
    """httpx client factory that disables SSL verification for corporate proxy."""
    kwargs.pop("verify", None)
    return httpx.AsyncClient(verify=False, **kwargs)


if config.lambda_mcp_url:
    MCP_SERVER_CONFIG = {
        "combined_mcp": {
            "url": config.lambda_mcp_url,
            "transport": "streamable_http",
            "httpx_client_factory": _no_ssl_client,
        },
    }
else:
    MCP_SERVER_CONFIG = {
        "pdf_reader": {"url": PDF_MCP_URL, "transport": "streamable_http"},
        "excel_reader": {"url": EXCEL_MCP_URL, "transport": "streamable_http"},
    }

ALL_MCP_TOOLS = PDF_TOOL_ALLOWLIST + EXCEL_TOOL_ALLOWLIST

PLAN_MCP_TOOLS = [
    "parse_pdf",
    "list_tables",
    "get_table_headers",
    "get_table_rows",
    "search_tables",
    "get_workbook_metadata",
    "read_data_from_excel",
    "get_merged_cells",
]

EXTRACT_MCP_TOOLS = [
    "get_table_rows",
    "get_table_metadata",
    "read_data_from_excel",
]
