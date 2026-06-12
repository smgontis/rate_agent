"""
Ingest node — receives verified S3 keys, downloads each file, parses inline,
and emits progress state.

PDF files are parsed using the in-process pdf_parser and cached in
inline_mcp_server._PDF_CACHE keyed by doc_id.
Excel files are written to a temp dir and cached in inline_mcp_server._EXCEL_CACHE
keyed by s3_key (so plan.py/extract.py can call get_workbook_metadata(s3_key=...)).
No S3 mcp-cache writes — all parsed data lives in-process memory.
"""

from __future__ import annotations

import logging
import os
import time as _time
from typing import Any

from src.logging_config import node_log, step_log

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig
from copilotkit.langgraph import copilotkit_emit_message, copilotkit_emit_state

from src.agent.state import AgentState, DocumentRef
from src.config import config as app_config

logger = logging.getLogger(__name__)


async def ingest_node(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
    """Download source documents from S3 and parse inline (PDF or Excel)."""
    try:
        thread_id = config.get("configurable", {}).get("thread_id", "unknown")
        s3_keys_log = state.get("s3_keys", [])
        _ingest_start = _time.perf_counter()
        logger.info("ingest_node entered", extra={"thread_id": thread_id, "s3_keys": len(s3_keys_log), "files": [k.split("/")[-1] for k in s3_keys_log]})
        node_log(logger, "node.enter", "ingest_node", thread_id, phase=state.get("phase", ""),
                 input_summary=[f"s3_keys:{len(s3_keys_log)}", f"files:{[k.split('/')[-1] for k in s3_keys_log]}"])

        ui_state: dict[str, Any] = {"phase": "parsing", "progress_message": "Parsing uploaded documents…"}
        await copilotkit_emit_state(config, ui_state)

        s3_keys = state.get("s3_keys", [])
        if not s3_keys:
            return {"phase": "error", "error": "No s3_keys provided to ingest_node."}

        session_id = config.get("configurable", {}).get("thread_id", "unknown")

        steps: list[dict] = []
        for key in s3_keys:
            fname = key.split("/")[-1]
            steps.append({"label": "Parsing document", "detail": fname, "status": "running"})
        ui_state["agent_steps"] = steps
        await copilotkit_emit_state(config, ui_state)

        _parse_start = _time.perf_counter()
        documents = await _parse_all_documents(s3_keys, session_id)
        step_log(logger, "ingest_node", thread_id, "inline", "parse_all_documents",
                 duration_ms=(_time.perf_counter() - _parse_start) * 1000)

        steps = [{"label": "Parsing document", "detail": d.get("filename", "?"), "status": "done"} for d in documents]
        ui_state["agent_steps"] = steps
        await copilotkit_emit_state(config, ui_state)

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
            try:
                await copilotkit_emit_state(config, ui_state)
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
            except Exception as _emit_err:
                logger.warning("renderSummaryCard emit failed for %s: %s", doc.get("filename", "?"), _emit_err)

        ui_state["phase"] = "plan_ready"
        ui_state["progress_message"] = None
        await copilotkit_emit_state(config, ui_state)

        ready_msg = (
            "Documents are ready. What would you like to extract? "
            "For example: *'Get COI rates from Table 1'* or *'Extract all mortality rates'*."
        )
        await copilotkit_emit_message(config, ready_msg)

        result: dict[str, Any] = {
            "phase": "plan_ready",
            "documents": documents,
            "agent_steps": steps,
            "messages": [AIMessage(content=ready_msg)],
        }
        node_log(logger, "node.exit", "ingest_node", thread_id, phase="plan_ready",
                 duration_ms=(_time.perf_counter() - _ingest_start) * 1000,
                 output_summary=[f"documents:{len(documents)}"])
        return result

    except Exception as exc:  # noqa: BLE001
        logger.exception("ingest_node failed")
        node_log(logger, "node.error", "ingest_node", thread_id, error=str(exc))
        return {"phase": "error", "error": str(exc)}


async def _parse_all_documents(s3_keys: list[str], session_id: str) -> list[dict]:
    """Download each S3 file to a temp dir and parse inline (PDF or Excel)."""
    import boto3
    s3 = boto3.client("s3")
    documents = []
    for s3_key in s3_keys:
        filename = s3_key.split("/")[-1]
        ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
        response = s3.get_object(Bucket=app_config.bucket_name, Key=s3_key)
        file_bytes = response["Body"].read()
        if ext == "pdf":
            doc_ref = await _parse_pdf_inline(file_bytes, filename, s3_key, session_id)
        elif ext in ("xlsx", "xls"):
            doc_ref = _parse_excel_inline(file_bytes, filename, s3_key, session_id)
        else:
            raise ValueError(f"Unsupported file type: {filename}")
        documents.append(doc_ref.model_dump())
    return documents


async def _parse_pdf_inline(
    file_bytes: bytes,
    filename: str,
    s3_key: str,
    session_id: str,
) -> DocumentRef:
    """Write PDF to temp dir, parse with pdf_parser, store in inline MCP cache."""
    from src.parser.pdf_parser import parse_pdf
    from src.agent.tools.inline_mcp_server import store_pdf_cache

    pdf_dir = os.path.join(os.environ.get("TEMP", "/tmp"), "pdf_uploads")
    os.makedirs(pdf_dir, exist_ok=True)
    local_path = os.path.join(pdf_dir, filename)
    with open(local_path, "wb") as f:
        f.write(file_bytes)

    parsed = parse_pdf(local_path, output_dir=pdf_dir)
    doc_id = f"inline:{filename}"

    all_tables = []
    for page in parsed.get("pages", []):
        for t in page.get("tables", []):
            all_tables.append({
                "table_index": len(all_tables),
                "page_number": page.get("page_number"),
                "rows": t.get("rows", 0),
                "columns": t.get("columns", 0),
                "headers": t.get("headers", []),
                "data": t.get("data", []),
                "cell_data": t.get("cell_data", []),
            })

    store_pdf_cache(doc_id, all_tables, parsed.get("total_pages", 0))
    logger.info("PDF parsed inline: %s — %d tables", filename, len(all_tables))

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


def _parse_excel_inline(
    file_bytes: bytes,
    filename: str,
    s3_key: str,
    session_id: str,
) -> DocumentRef:
    """Write Excel to temp dir, read metadata with openpyxl, store in inline MCP cache."""
    from src.agent.tools.inline_mcp_server import (
        get_workbook_metadata_inline,
        store_excel_cache,
    )

    excel_dir = os.path.join(os.environ.get("TEMP", "/tmp"), "excel_uploads")
    os.makedirs(excel_dir, exist_ok=True)
    local_path = os.path.join(excel_dir, filename)
    with open(local_path, "wb") as f:
        f.write(file_bytes)

    metadata = get_workbook_metadata_inline(local_path)
    sheets = metadata.get("sheets", [])
    sheet_names = [s["name"] for s in sheets if isinstance(s, dict)]

    # Cache by s3_key — plan.py/extract.py call get_workbook_metadata(s3_key=...)
    store_excel_cache(s3_key, local_path)
    logger.info("Excel parsed inline: %s — %d sheets", filename, len(sheet_names))

    doc_id = f"excel:{filename}"
    return DocumentRef(
        doc_id=doc_id,
        filename=filename,
        type="excel",
        s3_key=s3_key,
        local_path=local_path,
        session_id=session_id,
        table_count=len(sheets),
        sheet_names=sheet_names,
    )
