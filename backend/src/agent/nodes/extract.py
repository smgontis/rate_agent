"""
Extraction node — builds a CIRDocument from the confirmed Extraction Plan,
reads table data via MCP servers, populates the ProvenanceSidecar,
runs validation, and emits the Rate Table.

Column assignments come from the ExtractionPlanData (resolved by the LLM
using skills during plan generation). No CarrierConfig dependency.
"""

from __future__ import annotations

import logging
import time as _time
from datetime import datetime
from typing import Any

from copilotkit.langgraph import copilotkit_emit_state, copilotkit_emit_tool_call
from src.agent.interrupt import copilotkit_interrupt
from src.logging_config import node_log, step_log
from langchain_core.runnables import RunnableConfig
from langchain_mcp_adapters.client import MultiServerMCPClient

from src.agent.state import AgentState
from src.agent.tools.mcp_config import EXTRACT_MCP_TOOLS, MCP_SERVER_CONFIG
from src.agent.tools.mcp_utils import unwrap_mcp_result

logger = logging.getLogger(__name__)

_PAGE_SIZE = 100


async def extraction_node(
    state: AgentState, config: RunnableConfig
) -> dict[str, Any]:
    """Build CIRDocument from confirmed plan; run validation; emit Rate Table."""
    try:
        thread_id = config.get("configurable", {}).get("thread_id", "unknown")
        plan = state.get("extraction_plan") or {}
        _start = _time.perf_counter()
        logger.info(
            "extraction_node entered",
            extra={"thread_id": thread_id, "tables": len(plan.get("tables", [])),
                   "docs": len(state.get("documents", []))},
        )
        node_log(logger, "node.enter", "extraction_node", thread_id,
                 phase=state.get("phase", ""),
                 input_summary=[f"tables:{len(plan.get('tables', []))}", f"docs:{len(state.get('documents', []))}"])
        # Cumulative UI state — each emit replaces the frontend's state entirely
        prior_steps: list[dict] = list(state.get("agent_steps", []))
        extract_step: dict = {"label": "Extracting rate data", "detail": None, "status": "running"}
        ui: dict[str, Any] = {
            "phase": "extracting",
            "progress_message": "Extracting rate data from tables…",
            "agent_steps": prior_steps + [extract_step],
        }
        if state.get("render_extraction_plan"):
            ui["render_extraction_plan"] = state["render_extraction_plan"]
        await copilotkit_emit_state(config, ui)

        extraction_plan = state.get("extraction_plan") or {}
        raw_docs = state.get("documents", [])
        documents = [d.model_dump() if hasattr(d, "model_dump") else d for d in raw_docs]

        cir_document, sidecar, join_warnings = await _run_extraction(
            extraction_plan, documents, config
        )
        extract_step["status"] = "done"
        ui["agent_steps"] = prior_steps + [extract_step]

        if not cir_document or not isinstance(cir_document, dict) or not cir_document.get("source_file"):
            return {"phase": "error", "error": "Extraction produced no data. Check MCP tool logs."}

        validation_result = _validate_cir(cir_document)

        if join_warnings:
            existing_flags = validation_result.get("flags", [])
            validation_result["flags"] = existing_flags + [
                {"severity": w["severity"], "message": w["message"]} for w in join_warnings
            ]

        ui.update({
            "phase": "review_ready",
            "progress_message": None,
            "validation_result": validation_result,
        })
        await copilotkit_emit_state(config, ui)

        atoms = cir_document.get("atoms", [])
        if atoms:
            first = atoms[0]
            excluded = {"schema_type"}
            columns = [k for k in first.keys() if k not in excluded]
            flags_by_index: dict[int, list] = {}
            for flag_entry in validation_result.get("flags", []):
                idx = flag_entry.get("atom_index")
                if idx is not None:
                    flags_by_index[idx] = flag_entry.get("flags", [])
            rows = []
            for i, atom in enumerate(atoms):
                row = {k: v for k, v in atom.items() if k != "schema_type"}
                if i in flags_by_index:
                    row["validation_flags"] = flags_by_index[i]
                rows.append(row)

            # Determine schema_type from first atom
            schema_type_value = atoms[0].get("schema_type", "age_duration") if atoms else "age_duration"

            # Build per-table summary for frontend tab navigation
            tables_in_plan = extraction_plan.get("tables", [])
            table_entries: list[dict] = []
            if len(tables_in_plan) > 1:
                # Partition atoms evenly by plan table order (atoms appended sequentially)
                atoms_per_table = max(1, len(atoms) // len(tables_in_plan))
                for i, tp in enumerate(tables_in_plan):
                    start = i * atoms_per_table
                    end = start + atoms_per_table if i < len(tables_in_plan) - 1 else len(atoms)
                    t_flagged = sum(
                        1 for j in range(start, end) if j in flags_by_index
                    )
                    label = tp.get("format_name") or f"Table {tp.get('table_id', i + 1)}"
                    table_entries.append({
                        "table_id": tp.get("table_id", i + 1),
                        "label": label,
                        "row_count": end - start,
                        "schema_type": tp.get("schema_type", schema_type_value),
                        "flagged_count": t_flagged,
                    })
            else:
                tp = tables_in_plan[0] if tables_in_plan else {}
                label = tp.get("format_name") or "Extracted Rates"
                table_entries.append({
                    "table_id": tp.get("table_id", 1),
                    "label": label,
                    "row_count": len(atoms),
                    "schema_type": tp.get("schema_type", schema_type_value),
                    "flagged_count": validation_result.get("flagged_count", 0),
                })

            rate_table_data = {
                "rows": rows,
                "columns": columns,
                "flagged_count": validation_result.get("flagged_count", 0),
                "total_rows": validation_result.get("total_rows", len(atoms)),
                "schema_type": schema_type_value,
                "tables": table_entries,
            }
            ui["render_rate_table"] = rate_table_data
            await copilotkit_emit_state(config, ui)
            await copilotkit_emit_tool_call(
                config,
                name="renderRateTable",
                args=rate_table_data,
            )
            await copilotkit_emit_tool_call(
                config,
                name="extractRates",
                args={
                    "status": "success",
                    "total_rows": validation_result.get("total_rows", len(atoms)),
                    "tables": len(table_entries),
                    "flagged_count": validation_result.get("flagged_count", 0),
                },
            )

        atoms_count = len(cir_document.get("atoms", [])) if cir_document else 0
        node_log(logger, "node.exit", "extraction_node", thread_id, phase="review_ready",
                 duration_ms=(_time.perf_counter() - _start) * 1000,
                 output_summary=[f"atoms:{atoms_count}", f"flags:{validation_result.get('flagged_count', 0)}"])
        return_dict: dict[str, Any] = {
            "phase": "review_ready",
            "cir_document": cir_document,
            "sidecar": sidecar,
            "validation_result": validation_result,
            "agent_steps": ui.get("agent_steps", prior_steps),
        }
        if ui.get("render_rate_table"):
            return_dict["render_rate_table"] = ui["render_rate_table"]
        return return_dict

    except Exception as exc:  # noqa: BLE001
        logger.exception("extraction_node failed")
        node_log(logger, "node.error", "extraction_node", thread_id, error=str(exc))
        return {"phase": "error", "error": str(exc)}


async def _run_extraction(
    extraction_plan: dict[str, Any],
    documents: list,
    config: RunnableConfig,
) -> tuple[dict[str, Any], dict[str, Any], list[dict]]:
    """
    Iterate over plan tables, read data via MCP, build RateAtoms and ProvenanceRecords.
    Applies join_rules if present.

    MCP tools are called directly by this node — not routed through the LLM —
    because extraction is deterministic given column_assignments from the plan.
    The LLM made all inference decisions during plan generation; this node
    mechanically applies them row-by-row via MCP. Binding tools to an LLM here
    would add latency and non-determinism with no benefit.
    """
    from src.cir.schema import CIRDocument, RateAtom, SchemaType
    from src.provenance.sidecar import ProvenanceSidecar, build_pdf_record

    atoms: list[RateAtom] = []
    sidecar: ProvenanceSidecar = {}

    docs_by_id = {d.get("doc_id", d.get("filename", "")): d for d in documents}

    client = MultiServerMCPClient(MCP_SERVER_CONFIG)
    tools = await client.get_tools()
    tools_by_name = {t.name: t for t in tools}

    get_rows_tool = tools_by_name.get("get_table_rows")
    read_excel_tool = tools_by_name.get("read_data_from_excel")

    thread_id = config.get("configurable", {}).get("thread_id", "unknown")

    for table_plan in extraction_plan.get("tables", []):
        doc_id = table_plan.get("doc_id", "")
        table_id = table_plan.get("table_id")
        sheet_name = table_plan.get("sheet_name", "")
        column_assignments = table_plan.get("column_assignments", {})
        schema_type_str = table_plan.get("schema_type", "age_duration")
        try:
            schema_type = SchemaType(schema_type_str)
        except ValueError:
            logger.warning(
                "Unknown schema_type %r for table %s — falling back to AGE_DURATION",
                schema_type_str, table_plan.get("table_id"),
            )
            schema_type = SchemaType.AGE_DURATION

        doc_ref = docs_by_id.get(doc_id, {})
        doc_type = doc_ref.get("type", "pdf")

        plan_rate_id = table_plan.get("rate_id", "")
        plan_rate_type = table_plan.get("rate_type", "")

        _tbl_start = _time.perf_counter()
        if doc_type == "pdf" and get_rows_tool:
            session_id = doc_ref.get("session_id", "")
            table_atoms, table_records = await _extract_pdf_table(
                get_rows_tool, doc_id, table_id, column_assignments,
                schema_type, doc_ref, session_id,
                plan_rate_id=plan_rate_id, plan_rate_type=plan_rate_type,
            )
            step_log(logger, "extraction_node", thread_id, "mcp",
                     f"get_table_rows(table_id={table_id})",
                     duration_ms=(_time.perf_counter() - _tbl_start) * 1000)
        elif doc_type == "excel" and read_excel_tool:
            extraction_mode = table_plan.get("extraction_mode", "flat")
            if extraction_mode == "matrix_pivot" and table_plan.get("matrix_config"):
                table_atoms, table_records = await _extract_matrix_pivot(
                    read_excel_tool, doc_ref, table_plan,
                    plan_rate_id=plan_rate_id, plan_rate_type=plan_rate_type,
                    schema_type=schema_type,
                )
            else:
                table_atoms, table_records = await _extract_excel_table(
                    read_excel_tool, doc_ref, table_plan,
                    column_assignments, schema_type,
                    plan_rate_id=plan_rate_id, plan_rate_type=plan_rate_type,
                )
            step_log(logger, "extraction_node", thread_id, "mcp",
                     f"read_data_from_excel(sheet={sheet_name}, mode={extraction_mode if extraction_mode != 'flat' else 'matrix_pivot' if table_plan.get('matrix_config') else 'flat'})",
                     duration_ms=(_time.perf_counter() - _tbl_start) * 1000)
        else:
            logger.warning("No MCP tool available for doc_type=%s", doc_type)
            continue

        for atom, record in zip(table_atoms, table_records):
            atoms.append(atom)
            if record:
                sidecar[record.id] = record
                atoms[-1] = atoms[-1].model_copy(
                    update={"provenance_id": record.id}
                )

    # Apply join rules
    join_warnings: list[dict] = []
    for rule in extraction_plan.get("join_rules", []):
        factor_doc_id = rule.get("factor_doc_id", "")
        factor_doc_ref = docs_by_id.get(factor_doc_id, {})
        rule_session_id = factor_doc_ref.get("session_id", "")
        atoms, rule_warnings = await _apply_join_rule(
            rule, atoms, tools_by_name, rule_session_id, documents=documents
        )
        join_warnings.extend(rule_warnings)

    source_files = [d.get("filename", "") for d in documents]
    doc = CIRDocument(
        atoms=atoms,
        source_file=", ".join(source_files),
        extraction_timestamp=datetime.utcnow(),
    )
    sidecar_serialised = {k: v.model_dump() for k, v in sidecar.items()}
    return doc.model_dump(), sidecar_serialised, join_warnings


async def _extract_pdf_table(
    get_rows_tool,
    doc_id: str,
    table_id: int,
    column_assignments: dict,
    schema_type: Any,
    doc_ref: dict,
    session_id: str = "",
    plan_rate_id: str = "",
    plan_rate_type: str = "",
) -> tuple[list, list]:
    """Read PDF table rows via MCP and convert to RateAtoms."""
    from src.cir.schema import RateAtom
    from src.provenance.sidecar import build_pdf_record

    atoms = []
    records = []
    offset = 0

    while True:
        raw = await get_rows_tool.ainvoke({
            "doc_id": doc_id,
            "table_id": table_id,
            "session_id": session_id,
            "offset": offset,
            "limit": _PAGE_SIZE,
        })
        result = unwrap_mcp_result(raw)

        if isinstance(result, dict) and ("error" in result or result.get("isError")):
            logger.error("MCP get_table_rows error: %s", result.get("error") or result.get("content"))
            break

        rows = result.get("rows", []) if isinstance(result, dict) else []
        if not rows:
            break

        for row_data in rows:
            cells = row_data.get("cells", [])
            field_map = _apply_column_assignments(cells, column_assignments)

            try:
                atom = RateAtom.model_validate({
                    "schema_type": schema_type,
                    "rate_id": plan_rate_id,
                    "rate_type": plan_rate_type,
                    **_normalize_field_map(field_map),
                })
                atoms.append(atom)

                first_cell = cells[0] if cells else {}
                record = build_pdf_record(
                    source_file=doc_ref.get("filename", ""),
                    cell_dict={
                        "bbox": first_cell.get("bbox"),
                        "page": first_cell.get("page"),
                    },
                )
                records.append(record)
            except Exception:
                records.append(None)
                continue

        if result.get("returned", 0) < _PAGE_SIZE:
            break
        offset += _PAGE_SIZE

    return atoms, records


_EXCEL_PAGE_SIZE = 100  # rows per MCP call for Excel pagination


async def _read_excel_all_rows(read_excel_tool, s3_key: str, sheet_name: str) -> list | None:
    """Fetch all rows from an Excel sheet via paginated MCP calls.

    The MCP tool uses 1-based start_row/end_row. Returns None on error.
    """
    all_rows: list = []
    start_row = 1
    while True:
        end_row = start_row + _EXCEL_PAGE_SIZE - 1
        raw = await read_excel_tool.ainvoke({
            "s3_key": s3_key,
            "sheet_name": sheet_name,
            "start_row": start_row,
            "end_row": end_row,
        })
        result = unwrap_mcp_result(raw)
        if isinstance(result, dict) and ("error" in result or result.get("isError")):
            logger.error(
                "MCP read_data_from_excel error (rows %d-%d): %s",
                start_row, end_row,
                result.get("error") or result.get("content"),
            )
            return None
        page = result if isinstance(result, list) else result.get("data", []) if isinstance(result, dict) else []
        all_rows.extend(page)
        if len(page) < _EXCEL_PAGE_SIZE:
            break
        start_row += _EXCEL_PAGE_SIZE
    return all_rows


async def _extract_excel_table(
    read_excel_tool,
    doc_ref: dict,
    table_plan: dict,
    column_assignments: dict,
    schema_type: Any,
    plan_rate_id: str = "",
    plan_rate_type: str = "",
) -> tuple[list, list]:
    """Read Excel data via MCP and convert to RateAtoms."""
    from src.cir.schema import RateAtom

    atoms = []
    records = []
    s3_key = doc_ref.get("s3_key", "")
    sheet_names = doc_ref.get("sheet_names", [])
    table_id = table_plan.get("table_id", 0)

    # Prefer the explicit sheet_name the LLM recorded during planning.
    # Fall back to positional index for backward compat (PDF-style table_ids).
    plan_sheet_name = table_plan.get("sheet_name")
    if plan_sheet_name and plan_sheet_name in sheet_names:
        sheet_name = plan_sheet_name
    elif isinstance(table_id, int) and 0 <= table_id < len(sheet_names):
        sheet_name = sheet_names[table_id]
    elif sheet_names:
        sheet_name = sheet_names[0]
    else:
        logger.warning("No sheet_names for Excel doc %s — skipping", doc_ref.get("doc_id"))
        return atoms, records

    data_rows = await _read_excel_all_rows(read_excel_tool, s3_key, sheet_name)
    if data_rows is None:
        return atoms, records

    # Build a stable column-index → MCP key map from the first non-empty row.
    # MCP names column 0 after the Excel header (arbitrary string) and
    # columns 1+ as "col_1", "col_2", … so we can't rely on literal key names.
    col_index_to_key: dict[int, str] = {}
    for row in data_rows:
        if isinstance(row, dict) and row:
            for i, k in enumerate(row.keys()):
                col_index_to_key[i] = k
            break

    for row in data_rows:
        if isinstance(row, dict):
            field_map = {}
            for col_key, role in column_assignments.items():
                try:
                    idx = int(col_key)
                except (ValueError, TypeError):
                    idx = None
                if idx is not None:
                    mcp_key = col_index_to_key.get(idx)
                    if mcp_key and mcp_key in row:
                        field_map[role] = row[mcp_key]
                else:
                    # Fallback: treat col_key as a literal dict key
                    col_name = str(col_key)
                    if col_name in row:
                        field_map[role] = row[col_name]
        else:
            cells = [{"col_index": i, "value": v} for i, v in enumerate(row)]
            field_map = _apply_column_assignments(cells, column_assignments)

        try:
            normalized = _normalize_field_map(field_map)
            if schema_type.value in ("age_duration", "attained_age"):
                rate_val = normalized.get("rate")
                age_val = normalized.get("age")
                try:
                    float(rate_val)
                    int(age_val)
                except (TypeError, ValueError):
                    continue
            atom = RateAtom.model_validate({
                "schema_type": schema_type,
                "rate_id": plan_rate_id,
                "rate_type": plan_rate_type,
                **normalized,
            })
            atoms.append(atom)
            records.append(None)
        except Exception:
            continue

    return atoms, records


async def _extract_matrix_pivot(
    read_excel_tool,
    doc_ref: dict,
    table_plan: dict,
    plan_rate_id: str = "",
    plan_rate_type: str = "",
    schema_type=None,
) -> tuple[list, list]:
    """Read full Excel sheet and mechanically pivot matrix rows into RateAtoms.

    The LLM provides a compact matrix_config recipe; this function does
    the mechanical expansion — no LLM involvement.
    """
    from src.cir.schema import RateAtom, SchemaType

    if schema_type is None:
        schema_type = SchemaType.AGE_DURATION

    atoms = []
    records = []
    s3_key = doc_ref.get("s3_key", "")
    sheet_names = doc_ref.get("sheet_names", [])

    plan_sheet_name = table_plan.get("sheet_name")
    table_id = table_plan.get("table_id", 0)
    if plan_sheet_name and plan_sheet_name in sheet_names:
        sheet_name = plan_sheet_name
    elif isinstance(table_id, int) and 0 <= table_id < len(sheet_names):
        sheet_name = sheet_names[table_id]
    elif sheet_names:
        sheet_name = sheet_names[0]
    else:
        logger.warning("No sheet_names for Excel doc %s — skipping matrix pivot", doc_ref.get("doc_id"))
        return atoms, records

    data_rows = await _read_excel_all_rows(read_excel_tool, s3_key, sheet_name)
    if data_rows is None:
        return atoms, records

    mc = table_plan.get("matrix_config", {})
    row_axis = mc.get("row_axis", {})
    col_groups = mc.get("col_groups", [])
    cell_field = mc.get("cell_field", "rate")
    plan_constants = mc.get("constants", {})
    header_rows_to_skip = mc.get("header_rows_to_skip", 0)

    row_axis_field = row_axis.get("field", "duration")
    data_start_row = row_axis.get("start", header_rows_to_skip)

    effective_rows = data_rows[data_start_row:]

    # Build column-index → MCP key map from the first data row (after header skip).
    # Must be built post-slice: header rows can have different key ordering than data rows.
    col_index_to_key: dict[int, str] = {}
    for row in effective_rows:
        if isinstance(row, dict) and row:
            for i, k in enumerate(row.keys()):
                col_index_to_key[i] = k
            break

    def _get_cell(row: dict, col_idx: int):
        key = col_index_to_key.get(col_idx)
        return row.get(key) if key else None

    for row in effective_rows:
        if not isinstance(row, dict):
            continue

        duration_raw = _get_cell(row, 0)
        try:
            duration = int(duration_raw)
        except (TypeError, ValueError):
            continue  # header or label row

        for group in col_groups:
            g_start = group.get("start", 0)
            g_end = group.get("end", 0)
            g_age_start = group.get("age_start")
            g_constants = group.get("constants", {})

            for offset, col_idx in enumerate(range(g_start, g_end + 1)):
                rate_raw = _get_cell(row, col_idx)
                try:
                    rate = float(rate_raw)
                except (TypeError, ValueError):
                    rate = 0.0  # null cell = upper-triangle zero (attained age beyond base table)

                atom_fields: dict = {
                    row_axis_field: duration,
                    cell_field: rate,
                    **plan_constants,
                    **g_constants,
                }
                if g_age_start is not None:
                    atom_fields["age"] = g_age_start + offset

                try:
                    atom = RateAtom.model_validate({
                        "schema_type": schema_type,
                        "rate_id": plan_rate_id,
                        "rate_type": plan_rate_type,
                        **atom_fields,
                    })
                    atoms.append(atom)
                    records.append(None)
                except Exception:
                    continue

    return atoms, records


_FIELD_ALIASES: dict[str, str] = {
    # Canonical names (pass through)
    "rate_id": "rate_id",
    "rate_type": "rate_type",
    "age": "age",
    "gender": "gender",
    "band": "band",
    "uw_class": "uw_class",
    "rate": "rate",
    "duration": "duration",
    "rule": "rule",
    "effective_date": "effective_date",
    "start_date": "start_date",
    "declared_rate": "declared_rate",
    "investment_code": "investment_code",
    "rate_duration_period_code": "rate_duration_period_code",
    "multiplier": "multiplier",
}

# Patterns: any field name that contains these substrings maps to the target field.
# Order matters — more specific patterns first.
_FIELD_PATTERN_MAP: list[tuple[str, str]] = [
    ("age_check", None),          # discard — duplicate of age column
    ("attained_age", "age"),
    ("issue_age", "age"),
    ("age", "age"),
    ("duration", "duration"),
    ("gender", "gender"),
    ("band", "band"),
    ("uw_class", "uw_class"),
    ("uwclass", "uw_class"),
    ("improvement_scale", None),  # discard — not a RateAtom field
    ("factor", None),             # discard — improvement factors, not rates
    ("parameter", None),          # discard — input parameters sheet
    # Any column ending in _rate or containing "rate" maps to rate (last resort)
    ("rate", "rate"),
]


def _normalize_field_map(field_map: dict[str, Any]) -> dict[str, Any]:
    """Map LLM-invented column role names to canonical RateAtom field names.

    The LLM may name roles like 'Male_Base_Rate', 'Age_Check_Male', etc.
    We map these to RateAtom fields using a normalisation pass so that
    extraction works regardless of how the LLM chose to label the columns.
    Unknown roles that don't map to any RateAtom field are silently dropped.
    """
    normalized: dict[str, Any] = {}
    for role, value in field_map.items():
        role_lower = role.lower()

        # Direct match first
        if role_lower in _FIELD_ALIASES:
            canonical = _FIELD_ALIASES[role_lower]
            if canonical and value is not None:
                # Don't overwrite an already-set canonical field
                normalized.setdefault(canonical, value)
            continue

        # Pattern match
        matched = False
        for pattern, canonical in _FIELD_PATTERN_MAP:
            if pattern in role_lower:
                if canonical and value is not None:
                    normalized.setdefault(canonical, value)
                matched = True
                break

        if not matched:
            # Unknown role — drop silently
            pass

    return normalized


def _apply_column_assignments(
    cells: list[dict], column_assignments: dict
) -> dict[str, Any]:
    """Map cell values to field names using column_assignments from the plan."""
    field_map: dict[str, Any] = {}
    cells_by_idx = {c.get("col_index", i): c.get("value", "") for i, c in enumerate(cells)}

    for col_key, field_name in column_assignments.items():
        col_idx = int(col_key) if isinstance(col_key, str) and col_key.isdigit() else col_key
        if col_idx in cells_by_idx:
            field_map[field_name] = cells_by_idx[col_idx]

    return field_map


async def _apply_join_rule(
    rule: dict[str, Any],
    atoms: list,
    tools_by_name: dict,
    session_id: str = "",
    documents: list | None = None,
) -> tuple[list, list[dict]]:
    """Apply a join rule (multiply or lookup) across atoms. Returns (atoms, warnings)."""
    operation = rule.get("operation", "multiply")
    factor_doc_id = rule.get("factor_doc_id", "")
    factor_table_id = rule.get("factor_table_id", 0)
    join_key = rule.get("join_key", "")
    warnings: list[dict] = []

    docs_by_id = {d.get("doc_id", d.get("filename", "")): d for d in (documents or [])}

    # Three-level factor_doc_type resolution: rule field -> docs_by_id lookup -> "pdf"
    factor_doc_type = rule.get("factor_doc_type")
    if not factor_doc_type:
        factor_doc_ref = docs_by_id.get(factor_doc_id, {})
        factor_doc_type = factor_doc_ref.get("type") or "pdf"

    if operation == "lookup":
        logger.warning("join rule operation='lookup' is not implemented; skipping rule")
        return atoms, warnings

    if factor_doc_type == "excel":
        read_excel_tool = tools_by_name.get("read_data_from_excel")
        if not read_excel_tool:
            warnings.append({"severity": "WARNING", "message": f"join rule skipped: read_data_from_excel tool not available for factor doc {factor_doc_id}"})
            return atoms, warnings

        factor_doc_ref = docs_by_id.get(factor_doc_id)
        if not factor_doc_ref:
            warnings.append({"severity": "WARNING", "message": f"join rule skipped: factor doc {factor_doc_id} not found in documents"})
            return atoms, warnings

        s3_key = factor_doc_ref.get("s3_key", "")
        sheet_names = factor_doc_ref.get("sheet_names", [])

        if sheet_names and isinstance(factor_table_id, int) and 0 <= factor_table_id < len(sheet_names):
            sheet_name = sheet_names[factor_table_id]
        elif rule.get("factor_sheet_name"):
            sheet_name = rule["factor_sheet_name"]
        else:
            warnings.append({"severity": "WARNING", "message": f"join rule skipped: no sheet_name available for factor doc {factor_doc_id} table {factor_table_id}"})
            return atoms, warnings

        raw_factor = await read_excel_tool.ainvoke({"s3_key": s3_key, "sheet_name": sheet_name})
        factor_result = unwrap_mcp_result(raw_factor)

        if isinstance(factor_result, dict) and ("error" in factor_result or factor_result.get("isError")):
            warnings.append({"severity": "WARNING", "message": f"join rule skipped: read_data_from_excel error for {factor_doc_id}: {factor_result.get('error') or factor_result.get('content')}"})
            return atoms, warnings

        data_rows = factor_result if isinstance(factor_result, list) else factor_result.get("data", []) if isinstance(factor_result, dict) else []
        factor_lookup: dict[str, float] = {}
        for row in data_rows:
            if isinstance(row, dict):
                col_names = list(row.keys())
                if len(col_names) >= 2:
                    try:
                        factor_lookup[str(row[col_names[0]])] = float(row[col_names[1]])
                    except (ValueError, TypeError):
                        continue
    else:
        # PDF path — unchanged
        get_rows = tools_by_name.get("get_table_rows")
        if not get_rows:
            return atoms, warnings

        raw_factor = await get_rows.ainvoke({
            "doc_id": factor_doc_id,
            "table_id": factor_table_id,
            "session_id": session_id,
            "offset": 0,
            "limit": 10000,
        })
        factor_result = unwrap_mcp_result(raw_factor)

        if isinstance(factor_result, dict) and ("error" in factor_result or factor_result.get("isError")):
            logger.warning("Join rule failed: %s", factor_result.get("error") or factor_result.get("content"))
            return atoms, warnings

        factor_rows = factor_result.get("rows", []) if isinstance(factor_result, dict) else []
        factor_lookup = {}
        for row in factor_rows:
            cells = row.get("cells", [])
            if len(cells) >= 2:
                key_val = cells[0].get("value", "")
                factor_val = cells[1].get("value", "")
                try:
                    factor_lookup[str(key_val)] = float(factor_val)
                except (ValueError, TypeError):
                    continue

    updated_atoms = []
    for atom in atoms:
        atom_dict = atom.model_dump() if hasattr(atom, "model_dump") else dict(atom)
        key_value = str(atom_dict.get(join_key, ""))
        factor = factor_lookup.get(key_value)

        if factor is not None and operation == "multiply":
            current_rate = float(atom_dict.get("rate", 0))
            atom_dict["rate"] = current_rate * factor

        updated_atoms.append(type(atom).model_validate(atom_dict) if hasattr(atom, "model_validate") else atom)

    return updated_atoms, warnings


def _validate_cir(cir_document: dict[str, Any]) -> dict[str, Any]:
    """Run basic LifePRO conformance checks and return a validation summary."""
    from src.validation.rules import validate_atoms
    from src.cir.schema import CIRDocument

    doc = CIRDocument.model_validate(cir_document)
    flagged = validate_atoms(doc.atoms)

    return {
        "total_rows": len(doc.atoms),
        "flagged_count": len(flagged),
        "flags": [
            {
                "atom_index": idx,
                "flags": [f.model_dump() for f in atom_flags],
            }
            for idx, atom_flags in flagged
        ],
    }
