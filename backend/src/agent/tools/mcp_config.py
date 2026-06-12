"""
MCP server configuration — in-process FastMCP server on localhost.

All PDF and Excel tools run inside the backend process (inline_mcp_server.py).
The FastMCP server binds to 127.0.0.1:{INLINE_MCP_PORT} and is started during
FastAPI lifespan. langchain-mcp-adapters connects via streamable_http.
No Lambda endpoint, no Docker MCP containers needed.
"""

from __future__ import annotations

from src.config import config

_MCP_BASE_URL = f"http://127.0.0.1:{config.inline_mcp_port}/mcp"

MCP_SERVER_CONFIG = {
    "inline_mcp": {
        "url": _MCP_BASE_URL,
        "transport": "streamable_http",
    },
}

PDF_TOOL_ALLOWLIST = [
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

ALL_MCP_TOOLS = PDF_TOOL_ALLOWLIST + EXCEL_TOOL_ALLOWLIST

PLAN_MCP_TOOLS = [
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
