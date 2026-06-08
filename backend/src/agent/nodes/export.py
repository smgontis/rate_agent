"""
Export node — approval HITL gate, LifePRO CSV generation, S3 upload,
presigned download URL, and state transition to 'exported'.

Unit 5: stub only.
Unit 9: full implementation.
"""

from __future__ import annotations

import csv
import io
import logging
import time as _time
from datetime import datetime
from typing import Any, Literal

import json

from copilotkit.langgraph import copilotkit_emit_message, copilotkit_emit_state
from src.agent.interrupt import copilotkit_interrupt
from src.logging_config import node_log, step_log
from langchain_core.runnables import RunnableConfig
from langgraph.errors import GraphInterrupt
from langgraph.types import Command

from src.agent.reviewers.post_session import fire_background_reviewers
from src.agent.state import AgentState, HITLResponse
from src.config import config

logger = logging.getLogger(__name__)

# Column order per LifePRO output schema
_AGE_DURATION_COLUMNS = [
    "rate_id", "rate_type", "age", "gender", "band", "uw_class", "duration", "rate"
]
_ATTAINED_AGE_COLUMNS = [
    "rate_id", "rate_type", "gender", "band", "uw_class", "age", "rate"
]
_DECLARED_INTEREST_COLUMNS = [
    "rate_id", "rate_type", "rule", "effective_date", "start_date",
    "declared_rate", "investment_code", "rate_duration_period_code",
    "duration", "multiplier",
]


def _get_approval_row_counts(state: dict) -> tuple[int, int]:
    """Return (flagged_count, total_rows) for the approval card.

    Priority: validation_result > cir_document.atoms length.
    """
    validation_result = state.get("validation_result") or {}
    flagged_count = validation_result.get("flagged_count", 0)
    total_rows = validation_result.get("total_rows", 0)

    if total_rows == 0:
        cir = state.get("cir_document") or {}
        total_rows = len(cir.get("atoms", []))

    return flagged_count, total_rows


_MAX_REJECTIONS = 5


async def approval_hitl_node(
    state: AgentState, config: RunnableConfig
) -> Command[Literal["export_node", "plan_generation_node", "start_over_node"]]:
    """HITL gate: block until the actuary approves (or rejects) the Rate Table."""
    try:
        thread_id = config.get("configurable", {}).get("thread_id", "unknown")
        flagged_count, total_rows = _get_approval_row_counts(state)
        _start = _time.perf_counter()
        logger.info("approval_hitl_node entered", extra={"thread_id": thread_id, "total_rows": total_rows, "flagged": flagged_count})
        node_log(logger, "node.enter", "approval_hitl_node", thread_id,
                 phase=state.get("phase", ""),
                 input_summary=[f"rows:{total_rows}", f"flagged:{flagged_count}"])

        # Emit render state so the frontend displays the rate table card BEFORE we interrupt.
        # Without this the interrupt fires before the snapshot reaches the frontend,
        # making the rate table invisible during the approval step (BUG-V2-04).
        pre_interrupt_ui: dict[str, Any] = {"phase": "review_ready"}
        if state.get("render_extraction_plan"):
            pre_interrupt_ui["render_extraction_plan"] = state["render_extraction_plan"]
        if state.get("agent_steps"):
            pre_interrupt_ui["agent_steps"] = state["agent_steps"]
        await copilotkit_emit_state(config, pre_interrupt_ui)

        step_log(logger, "approval_hitl_node", thread_id, "hitl", "approval_interrupt")
        answer, _msgs = copilotkit_interrupt(
            action="approveAndExport",
            args={"flagged_count": flagged_count, "total_rows": total_rows},
        )

        try:
            parsed = json.loads(answer) if isinstance(answer, str) else answer
        except (json.JSONDecodeError, TypeError):
            parsed = answer
        hitl = HITLResponse.parse(parsed)
        if hitl.action == "approved":
            flagged_msg = f" ({flagged_count} flagged rows included)" if flagged_count > 0 else ""
            await copilotkit_emit_state(config, {"phase": "approved"})
            await copilotkit_emit_message(
                config,
                f"Approved — exporting {total_rows} rows to LifePRO CSV{flagged_msg}…",
            )
            node_log(logger, "node.exit", "approval_hitl_node", thread_id, phase="approved",
                     duration_ms=(_time.perf_counter() - _start) * 1000,
                     output_summary=["goto:export_node", "approved"])
            return Command(goto="export_node", update={"phase": "approved"})

        # Actuary rejected — route back through the LLM so it can update the plan
        rejection_count = state.get("rejection_count", 0)
        if rejection_count >= _MAX_REJECTIONS:
            await copilotkit_emit_message(
                config,
                "Maximum rejection cycles reached. Please start a new session.",
            )
            node_log(logger, "node.exit", "approval_hitl_node", thread_id, phase="error",
                     duration_ms=(_time.perf_counter() - _start) * 1000,
                     output_summary=["goto:start_over_node", "max_rejections"])
            return Command(
                goto="start_over_node",
                update={"phase": "error", "error": "Maximum rejection cycles reached."},
            )

        feedback_text = hitl.text or str(answer)
        await copilotkit_emit_message(
            config,
            f"Understood — revising the extraction plan. Feedback: *{feedback_text}*",
        )
        plan = state.get("extraction_plan") or {}
        node_log(logger, "node.exit", "approval_hitl_node", thread_id, phase="plan_generating",
                 duration_ms=(_time.perf_counter() - _start) * 1000,
                 output_summary=["goto:plan_generation_node", "rejected", f"rejection:{rejection_count + 1}"])
        return Command(
            goto="plan_generation_node",
            update={
                "rejection_count": rejection_count + 1,
                "rejection_feedback": feedback_text,
                "extraction_plan": {
                    **plan,
                    "pending_correction": feedback_text,
                },
            },
        )

    except GraphInterrupt:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.exception("approval_hitl_node failed")
        node_log(logger, "node.error", "approval_hitl_node", thread_id, error=str(exc))
        return Command(
            goto="start_over_node",
            update={"phase": "error", "error": str(exc)},
        )



async def export_node(
    state: AgentState, config: RunnableConfig
) -> dict[str, Any]:
    """Serialize CIRDocument to LifePRO CSV, upload to S3, return presigned URL."""
    try:
        thread_id = config.get("configurable", {}).get("thread_id", "unknown")
        cir = state.get("cir_document") or {}
        _start = _time.perf_counter()
        logger.info("export_node entered", extra={"thread_id": thread_id, "atoms": len(cir.get("atoms", []))})
        node_log(logger, "node.enter", "export_node", thread_id,
                 phase=state.get("phase", ""),
                 input_summary=[f"atoms:{len(cir.get('atoms', []))}"])
        prior_steps: list[dict] = list(state.get("agent_steps", []))
        export_step: dict = {"label": "Exporting CSV", "detail": None, "status": "running"}
        ui: dict[str, Any] = {
            "phase": "exporting",
            "agent_steps": prior_steps + [export_step],
        }
        await copilotkit_emit_state(config, ui)

        cir_document = state.get("cir_document") or {}
        if not cir_document or not cir_document.get("source_file"):
            return {
                "phase": "error",
                "error": "Export cannot proceed: no extraction data available. Please re-run extraction.",
            }
        csv_bytes, schema_type = _build_csv(cir_document)

        source_file = cir_document.get("source_file", "output")
        output_key = _build_output_key(source_file, schema_type)

        _s3_start = _time.perf_counter()
        _upload_to_s3(csv_bytes, output_key)
        download_url = _generate_presigned_get_url(output_key)
        step_log(logger, "export_node", thread_id, "s3", "upload_csv",
                 duration_ms=(_time.perf_counter() - _s3_start) * 1000)

        export_step["status"] = "done"
        ui.update({"phase": "exported", "download_url": download_url, "agent_steps": prior_steps + [export_step]})
        await copilotkit_emit_state(config, ui)

        fire_background_reviewers(state, thread_id)
        node_log(logger, "node.exit", "export_node", thread_id, phase="exported",
                 duration_ms=(_time.perf_counter() - _start) * 1000,
                 output_summary=[f"key:{output_key}", f"schema:{schema_type}"])

        return {
            "phase": "exported",
            "output_s3_key": output_key,
            "download_url": download_url,
            "agent_steps": prior_steps + [export_step],
        }

    except Exception as exc:  # noqa: BLE001
        logger.exception("export_node failed")
        node_log(logger, "node.error", "export_node", thread_id, error=str(exc))
        return {
            "phase": "error",
            "error": f"Export failed: {exc}. Please try again.",
        }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _build_csv(cir_document: dict[str, Any]) -> tuple[bytes, str]:
    """Serialize a CIRDocument dict to a LifePRO CSV byte string."""
    from src.cir.schema import CIRDocument, SchemaType

    doc = CIRDocument.model_validate(cir_document)

    # Determine schema type from first atom
    schema_type = SchemaType.AGE_DURATION
    if doc.atoms:
        schema_type = doc.atoms[0].schema_type

    column_map = {
        SchemaType.AGE_DURATION: _AGE_DURATION_COLUMNS,
        SchemaType.ATTAINED_AGE: _ATTAINED_AGE_COLUMNS,
        SchemaType.DECLARED_INTEREST: _DECLARED_INTEREST_COLUMNS,
    }
    columns = column_map.get(schema_type, _AGE_DURATION_COLUMNS)

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for atom in doc.atoms:
        writer.writerow(atom.model_dump())

    return buf.getvalue().encode("utf-8"), schema_type.value


def _build_output_key(source_file: str, schema_type: str) -> str:
    base = source_file.rsplit(".", 1)[0].rsplit("/", 1)[-1]
    ts = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    return f"{config.output_prefix}{base}_{schema_type}_{ts}.csv"


def _upload_to_s3(csv_bytes: bytes, output_key: str) -> None:
    import boto3
    from botocore.exceptions import ClientError

    s3 = boto3.client("s3")
    try:
        s3.put_object(
            Bucket=config.bucket_name,
            Key=output_key,
            Body=csv_bytes,
            ContentType="text/csv",
        )
    except ClientError as exc:
        raise RuntimeError(f"S3 put_object failed: {exc}") from exc


def _generate_presigned_get_url(output_key: str, ttl_seconds: int = 86400) -> str:
    import boto3

    s3 = boto3.client("s3")
    return s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": config.bucket_name, "Key": output_key},
        ExpiresIn=ttl_seconds,
    )
