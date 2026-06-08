"""Unwrap MCP tool results from langchain-mcp-adapters content-block format."""

from __future__ import annotations

import json
import logging
from typing import Any

logger = logging.getLogger(__name__)


def unwrap_mcp_result(result: Any) -> dict | list | str:
    """Extract usable data from an MCP tool invocation result.

    langchain-mcp-adapters (>=0.2) returns results as a list of content blocks:
        [{"type": "text", "text": "<json-string>", "id": "..."}]

    This function extracts and JSON-parses the text from the first block.
    """
    if isinstance(result, list) and len(result) > 0:
        block = result[0]
        if isinstance(block, dict) and "text" in block:
            text = block["text"]
            try:
                return json.loads(text)
            except (json.JSONDecodeError, TypeError):
                return text
        return result

    if isinstance(result, dict):
        return result

    if isinstance(result, str):
        try:
            return json.loads(result)
        except (json.JSONDecodeError, TypeError):
            return result

    return str(result)


def unwrap_or_raise(result: Any, tool_name: str = "MCP tool") -> dict | list | str:
    """Unwrap and raise RuntimeError if the result indicates an MCP error."""
    data = unwrap_mcp_result(result)
    if isinstance(data, dict):
        if data.get("isError"):
            raise RuntimeError(f"{tool_name}: {data.get('content', data)}")
        if "error" in data and not any(k for k in data if k != "error"):
            raise RuntimeError(f"{tool_name}: {data['error']}")
    return data
