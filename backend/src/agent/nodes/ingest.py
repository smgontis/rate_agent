"""
Ingest node — receives verified S3 keys, routes to the appropriate MCP server
for parsing, and emits progress state.

Supports multi-file uploads: PDFs go to parse_pdf (MCP), Excel files go to
get_workbook_metadata (MCP). Each parsed file produces a DocumentRef in state.

When LAMBDA_MCP_URL is set, a single combined Lambda endpoint handles both
PDF and Excel tools — no local file download required.
When using the Docker servers (LAMBDA_MCP_URL unset), PDFs are downloaded to
/tmp and passed as local_path; Excel files are written to EXCEL_FILES_PATH.
"""

from __future__ import annotations

import logging
import os
import time as _time
from typing import Any

from src.logging_config import node_log, step_log

from copilotkit.langgraph import copilotkit_emit_message, copilotkit_emit_state, copilotkit_emit_tool_call
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig
from langchain_mcp_adapters.client import MultiServerMCPClient

from src.agent.state import AgentState, DocumentRef
from src.agent.tools.mcp_config import (
    EXCEL_FILES_PATH,
    EXCEL_MCP_URL,
    MCP_SERVER_CONFIG,
    PDF_MCP_URL,
)
from src.agent.tools.mcp_utils import unwrap_mcp_result, unwrap_or_raise
from src.config import config as app_config

logger = logging.getLogger(__name__)


async def ingest_node(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
    """Download source documents from S3 and parse via MCP servers."""
    try:
        thread_id = config.get("configurable", {}).get("thread_id", "unknown")
        s3_keys_log = state.get("s3_keys", [])
        _ingest_start = _time.perf_counter()
        logger.info("ingest_node entered", extra={"thread_id": thread_id, "s3_keys": len(s3_keys_log), "files": [k.split("/")[-1] for k in s3_keys_log]})
        node_log(logger, "node.enter", "ingest_node", thread_id, phase=state.get("phase", ""),
                 input_summary=[f"s3_keys:{len(s3_keys_log)}", f"files:{[k.split('/')[-1] for k in s3_keys_log]}"])
        # Each copilotkit_emit_state call REPLACES the frontend's accumulated state,
        # so every call must include all keys the frontend needs (cumulative snapshot).
        ui_state: dict[str, Any] = {"phase": "parsing", "progress_message": "Parsing uploaded documents…"}
        await copilotkit_emit_state(config, ui_state)

        s3_keys = state.get("s3_keys", [])
        if not s3_keys:
            return {"phase": "error", "error": "No s3_keys provided to ingest_node."}

        session_id = config.get("configurable", {}).get("thread_id", "unknown")

        # Emit a running step per file before parsing
        steps: list[dict] = []
        for key in s3_keys:
            fname = key.split("/")[-1]
            steps.append({"label": "Parsing document", "detail": fname, "status": "running"})
        ui_state["agent_steps"] = steps
        await copilotkit_emit_state(config, ui_state)

        _mcp_start = _time.perf_counter()
        documents = await _parse_all_documents(s3_keys, session_id)
        step_log(logger, "ingest_node", thread_id, "mcp", "parse_all_documents",
                 duration_ms=(_time.perf_counter() - _mcp_start) * 1000)

        # Mark all parse steps done
        steps = [{"label": "Parsing document", "detail": d.get("filename", "?"), "status": "done"} for d in documents]
        ui_state["agent_steps"] = steps
        await copilotkit_emit_state(config, ui_state)

        # Use last doc for the summary card (single-doc common case; multi-doc uses last)
        summary_card: dict | None = None
        for doc in documents:
            sheet_names: list[str] = doc.get("sheet_names", [])
            table_summaries: list[dict] = doc.get("table_summaries", [])
            card = {
                "doc_name": doc.get("filename", doc.get("doc_id", "?")),
                "page_count": doc.get("page_count", 0),
                "table_count": doc.get("table_count", 0),
                "sheet_names": sheet_names,
                "table_summaries": table_summaries,
                "rate_types": [],
                "confidence_score": 0.0,
            }
            summary_card = card
            ui_state["render_summary_card"] = card
            try:
                await copilotkit_emit_state(config, ui_state)
                await copilotkit_emit_tool_call(config, name="renderSummaryCard", args=card)
                if sheet_names:
                    sheets_summary = ", ".join(f'"{s}"' for s in sheet_names)
                    msg = f"Parsed **{card['doc_name']}** — {len(sheet_names)} sheets found: {sheets_summary}."
                elif table_summaries:
                    lines = [f"Parsed **{card['doc_name']}** — {card['page_count']} pages, {card['table_count']} tables found.\n"]
                    for t in table_summaries:
                        hdrs = ", ".join(t["headers"][:5]) if t["headers"] else "no headers"
                        lines.append(f"- Table {t['table_index']} (page {t['page']}): {t['rows']}r × {t['columns']}c — columns: {hdrs}")
                    msg = "\n".join(lines)
                elif card["page_count"]:
                    msg = f"Parsed **{card['doc_name']}** — {card['page_count']} pages, {card['table_count']} tables found."
                else:
                    msg = f"Parsed **{card['doc_name']}** — {card['table_count']} tables found."
                await copilotkit_emit_message(config, msg)
            except Exception:
                logger.warning("renderSummaryCard emit failed for %s", doc.get("filename", "?"))

        ui_state["phase"] = "plan_ready"
        ui_state["progress_message"] = None
        await copilotkit_emit_state(config, ui_state)

        ready_msg = (
            "Documents are ready. What would you like to extract? "
            "For example: *'Get COI rates from Table 1'* or *'Extract all mortality rates'*."
        )
        # Stream immediately so the bubble appears before the run ends,
        # then persist as AIMessage so it survives checkpoint / page reload.
        await copilotkit_emit_message(config, ready_msg)

        result: dict[str, Any] = {
            "phase": "plan_ready",
            "documents": documents,
            "agent_steps": steps,
            "messages": [AIMessage(content=ready_msg)],
        }
        if summary_card is not None:
            result["render_summary_card"] = summary_card
        node_log(logger, "node.exit", "ingest_node", thread_id, phase="plan_ready",
                 duration_ms=(_time.perf_counter() - _ingest_start) * 1000,
                 output_summary=[f"documents:{len(documents)}"])
        return result

    except Exception as exc:  # noqa: BLE001
        logger.exception("ingest_node failed")
        node_log(logger, "node.error", "ingest_node", thread_id, error=str(exc))
        return {"phase": "error", "error": str(exc)}


async def _parse_all_documents(s3_keys: list[str], session_id: str) -> list[dict]:
    """Route each S3 key to the appropriate MCP parser."""
    use_lambda = bool(app_config.lambda_mcp_url)

    if use_lambda:
        client = MultiServerMCPClient(MCP_SERVER_CONFIG)
        documents = []
        for s3_key in s3_keys:
            filename = s3_key.split("/")[-1]
            ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
            if ext == "pdf":
                if app_config.use_inline_pdf:
                    doc_ref = await _parse_pdf_inline_from_s3(filename, s3_key, session_id)
                else:
                    doc_ref = await _parse_pdf_lambda(client, filename, s3_key, session_id)
            elif ext in ("xlsx", "xls"):
                doc_ref = await _parse_excel_lambda(client, filename, s3_key, session_id)
            else:
                raise ValueError(f"Unsupported file type for key: {s3_key}")
            documents.append(doc_ref.model_dump())
        return documents

    # --- Docker MCP servers (local dev) ---
    import boto3
    s3 = boto3.client("s3")

    mcp_servers: dict = {"excel_reader": {"url": EXCEL_MCP_URL, "transport": "streamable_http"}}
    if not app_config.use_inline_pdf:
        mcp_servers["pdf_reader"] = {"url": PDF_MCP_URL, "transport": "streamable_http"}

    client = MultiServerMCPClient(mcp_servers)
    documents = []
    for s3_key in s3_keys:
        response = s3.get_object(Bucket=app_config.bucket_name, Key=s3_key)
        file_bytes = response["Body"].read()
        filename = s3_key.split("/")[-1]
        ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""

        if ext == "pdf":
            doc_ref = await _parse_pdf_docker(client, file_bytes, filename, s3_key, session_id)
        elif ext in ("xlsx", "xls"):
            doc_ref = await _parse_excel_docker(client, file_bytes, filename, s3_key, session_id)
        else:
            raise ValueError(f"Unsupported file type for key: {s3_key}")
        documents.append(doc_ref.model_dump())

    return documents


# ---------------------------------------------------------------------------
# Inline PDF from S3 (USE_INLINE_PDF=true with Lambda for Excel)
# ---------------------------------------------------------------------------


async def _parse_pdf_inline_from_s3(
    filename: str,
    s3_key: str,
    session_id: str,
) -> DocumentRef:
    """Download PDF from S3, parse locally, and upload parsed JSON to S3 cache."""
    import json as _json

    import boto3

    s3 = boto3.client("s3")
    pdf_dir = os.path.join(os.environ.get("TEMP", "/tmp"), "pdf_uploads")
    os.makedirs(pdf_dir, exist_ok=True)
    local_path = os.path.join(pdf_dir, filename)

    response = s3.get_object(Bucket=app_config.bucket_name, Key=s3_key)
    file_bytes = response["Body"].read()
    with open(local_path, "wb") as f:
        f.write(file_bytes)

    doc_id, parsed = _parse_pdf_inline(local_path, filename)

    # Lambda list_tables / get_table_rows expect a flat cache:
    # { "doc_id": ..., "total_pages": ..., "tables": [ {table_index, page_number, ...} ] }
    # Our parser produces per-page structure — flatten here before uploading.
    all_tables = []
    for page in parsed.get("pages", []):
        for t in page.get("tables", []):
            all_tables.append({
                "table_index": len(all_tables),
                "page_number": page.get("page_number"),
                "id": t.get("id", len(all_tables)),
                "rows": t.get("rows", 0),
                "columns": t.get("columns", 0),
                "headers": t.get("headers", []),
                "data": t.get("data", []),
                "cell_data": t.get("cell_data", []),
            })

    flat_cache = {
        "doc_id": doc_id,
        "total_pages": parsed.get("total_pages", 0),
        "tables": all_tables,
    }

    cache_key = f"{session_id}/mcp-cache/{doc_id}.json"
    s3.put_object(
        Bucket=app_config.bucket_name,
        Key=cache_key,
        Body=_json.dumps(flat_cache).encode("utf-8"),
        ContentType="application/json",
    )
    logger.info("Uploaded PDF cache to S3: %s", cache_key)

    # Build per-table summaries for the ingest summary card (headers + dimensions only)
    table_summaries = [
        {
            "table_index": t["table_index"] + 1,
            "page": t["page_number"],
            "rows": t["rows"],
            "columns": t["columns"],
            "headers": [h for h in t["headers"] if h],
        }
        for t in all_tables
    ]

    return DocumentRef(
        doc_id=doc_id,
        filename=filename,
        type="pdf",
        s3_key=s3_key,
        local_path=local_path,
        session_id=session_id,
        page_count=parsed.get("total_pages", 0),
        table_count=len(all_tables),
        table_summaries=table_summaries,
    )


# ---------------------------------------------------------------------------
# Lambda path — s3_key passed directly to the Lambda tool
# ---------------------------------------------------------------------------

def _build_parse_key(s3_key: str, session_id: str, doc_type: str) -> str:
    """Build the correct key for MCP tool calls.

    PDF MCP expects session_id/<filename> format for session-based caching.
    Excel MCP uses the raw S3 key directly.
    If the key already contains the session_id prefix, return as-is to avoid
    double-prefixing which was causing 404 on first parse attempt (BUG-010).
    """
    if doc_type != "pdf":
        return s3_key
    if session_id and s3_key.startswith(session_id + "/"):
        return s3_key
    filename = s3_key.rsplit("/", 1)[-1]
    return f"{session_id}/{filename}"


async def _parse_pdf_lambda(
    client: MultiServerMCPClient,
    filename: str,
    s3_key: str,
    session_id: str,
) -> DocumentRef:
    tools = await client.get_tools()
    parse_tool = next(t for t in tools if t.name == "parse_pdf")
    parse_key = _build_parse_key(s3_key, session_id, "pdf")
    raw = await parse_tool.ainvoke({"s3_key": parse_key, "session_id": session_id})
    result = unwrap_or_raise(raw, "parse_pdf")
    doc_id = result["doc_id"] if isinstance(result, dict) else str(result)
    return DocumentRef(
        doc_id=doc_id,
        filename=filename,
        type="pdf",
        s3_key=s3_key,
        local_path="",
        session_id=session_id,
        page_count=result.get("page_count", 0) if isinstance(result, dict) else 0,
        table_count=result.get("table_count", 0) if isinstance(result, dict) else 0,
    )


async def _parse_excel_lambda(
    client: MultiServerMCPClient,
    filename: str,
    s3_key: str,
    session_id: str,
) -> DocumentRef:
    import json as _json

    import boto3

    tools = await client.get_tools()
    metadata_tool = next(t for t in tools if t.name == "get_workbook_metadata")
    raw = await metadata_tool.ainvoke({"s3_key": s3_key})
    metadata = unwrap_or_raise(raw, "get_workbook_metadata")
    doc_id = f"excel:{filename}"
    sheets = metadata.get("sheets", []) if isinstance(metadata, dict) else []
    sheet_names = [s["name"] for s in sheets if isinstance(s, dict) and "name" in s]
    sheet_count = len(sheets)

    # Upload metadata to S3 cache so Lambda doc_id-based tools can find it.
    # Lambda looks for: {session_id}/mcp-cache/{doc_id}.json
    cache_payload = {"doc_id": doc_id, "s3_key": s3_key, "metadata": metadata}
    cache_key = f"{session_id}/mcp-cache/{doc_id}.json"
    s3 = boto3.client("s3")
    s3.put_object(
        Bucket=app_config.bucket_name,
        Key=cache_key,
        Body=_json.dumps(cache_payload).encode("utf-8"),
        ContentType="application/json",
    )
    logger.info("Uploaded Excel cache to S3: %s", cache_key)

    return DocumentRef(
        doc_id=doc_id,
        filename=filename,
        type="excel",
        s3_key=s3_key,
        local_path="",
        session_id=session_id,
        table_count=sheet_count,
        sheet_names=sheet_names,
    )


# ---------------------------------------------------------------------------
# Docker path — download locally then pass local_path / filename
# ---------------------------------------------------------------------------

async def _parse_pdf_docker(
    client: MultiServerMCPClient | None,
    file_bytes: bytes,
    filename: str,
    s3_key: str,
    session_id: str = "",
) -> DocumentRef:
    """Write PDF to temp dir and parse via inline parser or pdf-reader-mcp."""
    pdf_dir = "/tmp/pdf_uploads"
    os.makedirs(pdf_dir, exist_ok=True)
    local_path = os.path.join(pdf_dir, filename)
    with open(local_path, "wb") as f:
        f.write(file_bytes)

    if app_config.use_inline_pdf:
        doc_id, _ = _parse_pdf_inline(local_path, filename)
    else:
        if client is None:
            raise RuntimeError("MCP client is None but USE_INLINE_PDF is not set")
        tools = await client.get_tools()
        parse_tool = next(t for t in tools if t.name == "parse_pdf")
        raw = await parse_tool.ainvoke({"local_path": local_path})
        result = unwrap_or_raise(raw, "parse_pdf")
        doc_id = result["doc_id"] if isinstance(result, dict) else str(result)

    return DocumentRef(
        doc_id=doc_id,
        filename=filename,
        type="pdf",
        s3_key=s3_key,
        local_path=local_path,
        session_id=session_id,
    )


def _parse_pdf_inline(local_path: str, filename: str) -> tuple[str, dict]:
    """Parse PDF using in-process pdf_parser and store result in /tmp.

    Returns (doc_id, parsed_dict) so callers can upload parsed JSON to S3 cache.
    """
    import json as _json

    from src.parser.pdf_parser import parse_pdf

    output_dir = "/tmp/pdf_uploads"
    parsed = parse_pdf(local_path, output_dir=output_dir)

    doc_id = f"inline:{filename}"
    out_path = os.path.join(output_dir, f"{os.path.splitext(filename)[0]}_parsed.json")
    with open(out_path, "w", encoding="utf-8") as f:
        _json.dump(parsed, f)

    logger.info("Inline PDF parse complete: %s → %s (%d pages)", filename, out_path, parsed.get("total_pages", 0))
    return doc_id, parsed


async def _parse_excel_docker(
    client: MultiServerMCPClient,
    file_bytes: bytes,
    filename: str,
    s3_key: str,
    session_id: str = "",
) -> DocumentRef:
    """Write Excel to shared volume and call excel-mcp get_workbook_metadata."""
    excel_dir = EXCEL_FILES_PATH
    os.makedirs(excel_dir, exist_ok=True)
    local_path = os.path.join(excel_dir, filename)
    with open(local_path, "wb") as f:
        f.write(file_bytes)

    tools = await client.get_tools()
    metadata_tool = next(t for t in tools if t.name == "get_workbook_metadata")
    raw = await metadata_tool.ainvoke({"filepath": filename})
    unwrap_or_raise(raw, "get_workbook_metadata")

    doc_id = f"excel:{filename}"
    return DocumentRef(
        doc_id=doc_id,
        filename=filename,
        type="excel",
        s3_key=s3_key,
        local_path=local_path,
        session_id=session_id,
    )
