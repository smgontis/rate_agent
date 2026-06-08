"""FastAPI entrypoint for the rate-extraction LangGraph agent."""

from __future__ import annotations

import asyncio
import logging
import sys
import time
from contextlib import asynccontextmanager

# psycopg requires SelectorEventLoop on Windows (ProactorEventLoop breaks async connections)
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from dotenv import load_dotenv
load_dotenv()  # loads backend/.env before any module reads env vars

from typing import Any as _Any
from copilotkit import LangGraphAGUIAgent
from ag_ui.core.types import RunAgentInput as _RunAgentInput
from ag_ui.encoder import EventEncoder
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse as _StreamingResponse
from pydantic import BaseModel


class RunAgentInput(_RunAgentInput):
    """RunAgentInput with state defaulting to None (CopilotKit v2 omits it)."""
    state: _Any = None

from src.agent.graph import compile_graph
from src.agent.tools.s3 import generate_presigned_put_url, verify_upload
from src.config import config
from src.db.connection import run_migrations
from src.logging_config import setup_logging, log_context
from src.middleware import RequestLoggingMiddleware

setup_logging()
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# App lifespan — initialize Aurora checkpointer before serving requests
# ---------------------------------------------------------------------------

_graph = None


class _GraphProxy:
    """Defers all attribute access to the compiled graph set during lifespan.

    Allows LangGraphAGUIAgent to be registered at module load time while the
    actual graph is wired up later inside the FastAPI lifespan startup hook.
    """

    def __getattr__(self, name: str):
        if _graph is None:
            raise RuntimeError("Graph not initialized — lifespan has not run yet")
        return getattr(_graph, name)


def _validate_env() -> None:
    # AppConfig (Pydantic BaseSettings) already validates required fields at import time.
    # Log effective configuration here for operator visibility.
    logger.info("BUCKET_NAME=%s OUTPUT_PREFIX=%s BEDROCK_MODEL_ID=%s",
                config.bucket_name, config.output_prefix, config.bedrock_model_id)
    if config.use_inline_pdf:
        logger.info("USE_INLINE_PDF=true — using inline PDF parser (pdf-reader-mcp not required)")
    else:
        logger.warning(
            "USE_INLINE_PDF not set — pdf-reader-mcp must be reachable at %s "
            "or ingest_node will fail on PDFs. Set USE_INLINE_PDF=true for local dev.",
            config.pdf_mcp_url,
        )


def _assert_routes(app: FastAPI) -> None:
    registered = {r.path for r in app.routes}
    assert "/upload-complete" in registered, "upload-complete route not registered — check main.py"


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _graph
    _validate_env()
    _assert_routes(app)
    database_url = config.database_url
    if database_url:
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
        from psycopg_pool import AsyncConnectionPool
        async with AsyncConnectionPool(
            conninfo=database_url,
            min_size=2,
            max_size=10,
            kwargs={"autocommit": True, "prepare_threshold": 0},
            check=AsyncConnectionPool.check_connection,
            max_idle=60.0,
            open=False,
        ) as pool:
            await pool.open()
            checkpointer = AsyncPostgresSaver(conn=pool)
            await checkpointer.setup()
            logger.info("Aurora PostgreSQL checkpointer ready")
            await run_migrations()
            _graph = compile_graph(checkpointer)
            yield
    else:
        from langgraph.checkpoint.memory import MemorySaver
        logger.warning("DATABASE_URL not set — using in-memory checkpointer (sessions not persisted)")
        _graph = compile_graph(MemorySaver())
        yield


app = FastAPI(title="Rate Extraction Agent", version="1.0.0", lifespan=lifespan)

app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# AG-UI agent endpoint (POST /)
# _GraphProxy defers graph access to request time, after lifespan has run.
# ---------------------------------------------------------------------------


_agent = LangGraphAGUIAgent(
    name="rate_extraction_agent",
    description="Insurance rate extraction agent with generative UI.",
    graph=_GraphProxy(),
)

@app.post("/")
async def langgraph_agent_endpoint(input_data: RunAgentInput, request: Request):
    """AG-UI endpoint — state field is optional (CopilotKit v2 omits it)."""
    encoder = EventEncoder(accept=request.headers.get("accept"))

    # Set thread_id in log context so all node logs carry the session correlator.
    thread_id = ""
    try:
        thread_id = (input_data.config or {}).get("configurable", {}).get("thread_id", "")
    except Exception:
        pass
    if thread_id:
        log_context.set(thread_id)

    start = time.perf_counter()
    logger.info("agent_run started", extra={"thread_id": thread_id})

    async def event_generator():
        try:
            async for event in _agent.run(input_data):
                yield encoder.encode(event)
        except Exception as exc:
            elapsed = round((time.perf_counter() - start) * 1000, 1)
            logger.exception("agent_run stream error", extra={"thread_id": thread_id, "ms": elapsed})
            raise
        elapsed = round((time.perf_counter() - start) * 1000, 1)
        logger.info("agent_run finished", extra={"thread_id": thread_id, "ms": elapsed})

    return _StreamingResponse(event_generator(), media_type=encoder.get_content_type())


@app.post("/debug-stream")
async def debug_stream(request: Request) -> StreamingResponse:
    """Temporary debug endpoint — bypasses add_langgraph_fastapi_endpoint."""
    from fastapi.responses import StreamingResponse as SR
    from ag_ui.core.types import RunAgentInput
    from ag_ui.encoder import EventEncoder

    try:
        body = await request.json()
        input_data = RunAgentInput(**body)
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=422)

    encoder = EventEncoder(accept=request.headers.get("accept"))

    async def gen():
        try:
            async for event in _agent.run(input_data):
                encoded = encoder.encode(event)
                logger.info("DEBUG STREAM yielding: %s", repr(encoded[:80]))
                yield encoded
        except Exception as exc:
            logger.exception("DEBUG STREAM exception in generator: %s", exc)
            yield f"data: {{\"error\": \"{exc}\"}}\n\n"

    return SR(gen(), media_type=encoder.get_content_type())

# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------


@app.get("/health")
async def health() -> JSONResponse:
    return JSONResponse({"status": "ok"})


@app.get("/health/s3")
async def health_s3() -> JSONResponse:
    """Verify AWS credentials and S3 bucket access. Useful for diagnosing 403 upload errors."""
    import boto3
    from botocore.config import Config
    from botocore.exceptions import ClientError

    cfg = Config(signature_version="s3v4")
    try:
        sts = boto3.client("sts", region_name="us-east-1", config=cfg)
        identity = sts.get_caller_identity()
        s3 = boto3.client("s3", region_name="us-east-1", config=cfg)
        s3.head_bucket(Bucket=config.bucket_name)
        return JSONResponse({
            "status": "ok",
            "bucket": config.bucket_name,
            "identity": {
                "Account": identity.get("Account"),
                "Arn": identity.get("Arn"),
            },
        })
    except ClientError as exc:
        return JSONResponse({"status": "error", "detail": str(exc)}, status_code=503)
    except Exception as exc:
        return JSONResponse({"status": "error", "detail": str(exc)}, status_code=503)


# ---------------------------------------------------------------------------
# Presigned PUT URL endpoint (browser-direct S3 upload)
# ---------------------------------------------------------------------------


@app.get("/state/{thread_id}")
async def get_thread_state(thread_id: str, user_id: str = "") -> JSONResponse:
    """Return persisted render keys for a thread. Validates user_id ownership when provided."""
    try:
        cfg = {"configurable": {"thread_id": thread_id}}
        snapshot = await _graph.aget_state(cfg)
        if not snapshot or not snapshot.values:
            return JSONResponse({})
        v = snapshot.values

        # Ownership check: if the session has a user_id and the caller provides one, they must match
        session_user_id = v.get("user_id", "")
        if user_id and session_user_id and user_id != session_user_id:
            return JSONResponse({"error": "Forbidden"}, status_code=403)

        result: dict = {}
        for key in ("phase", "render_summary_card", "render_extraction_plan", "render_rate_table",
                    "download_url", "agent_steps", "validation_result", "error"):
            if key in v and v[key] is not None:
                result[key] = v[key]
        return JSONResponse(result)
    except Exception as exc:
        logger.exception("get_thread_state failed")
        return JSONResponse({"error": str(exc)}, status_code=500)


@app.get("/messages/{thread_id}")
async def get_thread_messages(thread_id: str) -> JSONResponse:
    """Return the LangGraph message history for a thread (for E2E test tooling)."""
    try:
        cfg = {"configurable": {"thread_id": thread_id}}
        snapshot = await _graph.aget_state(cfg)
        if not snapshot or not snapshot.values:
            return JSONResponse([])
        messages = snapshot.values.get("messages", [])
        result = []
        for m in messages:
            d = m.dict() if hasattr(m, "dict") else (m if isinstance(m, dict) else {})
            result.append({"type": d.get("type", ""), "id": d.get("id", ""), "content": d.get("content", "")})
        return JSONResponse(result)
    except Exception as exc:
        logger.exception("get_thread_messages failed")
        return JSONResponse({"error": str(exc)}, status_code=500)


@app.get("/pending/{thread_id}")
async def get_pending_state(thread_id: str) -> JSONResponse:
    """Return pending interrupt data for a thread (for E2E test tooling)."""
    try:
        cfg = {"configurable": {"thread_id": thread_id}}
        snapshot = await _graph.aget_state(cfg)
        if not snapshot or not snapshot.values:
            return JSONResponse({})
        v = snapshot.values
        result: dict = {}
        for key in ("pending_clarification_questions", "pending_clarification_answers",
                    "phase", "extraction_plan", "render_extraction_plan"):
            if key in v and v[key] is not None:
                result[key] = v[key]
        # Also surface next node
        result["next"] = list(snapshot.next) if snapshot.next else []
        return JSONResponse(result)
    except Exception as exc:
        logger.exception("get_pending_state failed")
        return JSONResponse({"error": str(exc)}, status_code=500)


@app.post("/upload-url")
async def upload_url(filename: str, content_type: str, thread_id: str) -> JSONResponse:
    """Return a presigned PUT URL for direct browser-to-S3 upload."""
    try:
        url, key = generate_presigned_put_url(filename, content_type, thread_id)
        return JSONResponse({"presignedPutUrl": url, "s3Key": key})
    except Exception as exc:
        logger.exception("upload_url failed")
        return JSONResponse({"error": str(exc)}, status_code=500)


# ---------------------------------------------------------------------------
# Upload-complete notification endpoint
# ---------------------------------------------------------------------------


class UploadCompleteRequest(BaseModel):
    s3_keys: list[str]
    thread_id: str


async def _bootstrap_agent(s3_keys: list[str], thread_id: str) -> None:
    """Seed the LangGraph checkpoint with s3_keys so the first CopilotKit message finds them.

    Does NOT run the graph — ingest_node runs when the user sends the first chat message
    via CopilotKit, which supplies the proper AG-UI streaming context for HITL interrupts.
    """
    try:
        config = {"configurable": {"thread_id": thread_id}}
        # Reset plan_correction_count so re-uploading into a session that previously hit the
        # correction limit starts a full fresh cycle.
        await _graph.aupdate_state(config, {
            "s3_keys": s3_keys,
            "phase": "ready",
            "documents": [],
            "plan_correction_count": 0,
            "render_summary_card": None,
            "render_extraction_plan": None,
            "render_rate_table": None,
        }, as_node="chat_node")
        logger.info("Bootstrapped thread_id=%s with %d s3_key(s)", thread_id, len(s3_keys))
    except Exception:
        logger.exception("_bootstrap_agent failed for thread_id=%s", thread_id)


_MID_FLOW_PHASES = {"parsing", "plan_generating", "plan_ready", "extracting", "review_ready"}


@app.post("/upload-complete")
async def upload_complete(body: UploadCompleteRequest) -> JSONResponse:
    """Verify uploads succeeded and seed s3_keys into LangGraph state before returning.

    Awaits _bootstrap_agent directly (not as a background task) so the checkpoint
    is written before the frontend fires the CopilotKit agent run — preventing the
    race where chat_node sees empty s3_keys and gives pre-upload guidance.
    """
    try:
        # Refuse re-upload while an extraction is actively in progress to avoid
        # silently destroying mid-flow work.
        config = {"configurable": {"thread_id": body.thread_id}}
        try:
            snapshot = await _graph.aget_state(config)
            current_phase = (snapshot.values or {}).get("phase", "idle") if snapshot else "idle"
        except Exception:
            current_phase = "idle"

        if current_phase in _MID_FLOW_PHASES:
            return JSONResponse(
                {"error": f"Session is mid-flow (phase={current_phase!r}) — complete or reset the current extraction before re-uploading."},
                status_code=409,
            )

        for key in body.s3_keys:
            verify_upload(key)
        await _bootstrap_agent(body.s3_keys, body.thread_id)
        return JSONResponse({"status": "ok", "s3Keys": body.s3_keys, "threadId": body.thread_id})
    except FileNotFoundError as exc:
        return JSONResponse({"error": str(exc)}, status_code=404)
    except Exception as exc:
        logger.exception("upload_complete failed")
        return JSONResponse({"error": str(exc)}, status_code=500)


# ---------------------------------------------------------------------------
# Presigned URL refresh endpoint (for expired 24h download links)
# ---------------------------------------------------------------------------


@app.post("/refresh-download-url")
async def refresh_download_url(output_s3_key: str) -> JSONResponse:
    """Regenerate a presigned GET URL for an already-exported CSV."""
    from src.agent.tools.s3 import generate_presigned_get_url

    try:
        url = generate_presigned_get_url(output_s3_key)
        return JSONResponse({"downloadUrl": url})
    except Exception as exc:
        logger.exception("refresh_download_url failed")
        return JSONResponse({"error": str(exc)}, status_code=500)


# ---------------------------------------------------------------------------
# CRUD — session, atom, and skill management
# ---------------------------------------------------------------------------


@app.delete("/session/{thread_id}")
async def delete_session(thread_id: str) -> JSONResponse:
    """Delete a session and all its Aurora checkpoints."""
    database_url = config.database_url
    if not database_url:
        return JSONResponse({"status": "ok", "message": "In-memory mode — no sessions persisted."})
    try:
        import asyncpg
        conn = await asyncpg.connect(database_url)
        try:
            await conn.execute("DELETE FROM checkpoints WHERE thread_id = $1", thread_id)
            await conn.execute("DELETE FROM checkpoint_writes WHERE thread_id = $1", thread_id)
            await conn.execute("DELETE FROM checkpoint_blobs WHERE thread_id = $1", thread_id)
            await conn.execute("DELETE FROM sessions WHERE thread_id = $1", thread_id)
        finally:
            await conn.close()
        return JSONResponse({"status": "ok", "thread_id": thread_id})
    except Exception as exc:
        logger.exception("delete_session failed")
        return JSONResponse({"error": str(exc)}, status_code=500)


@app.delete("/session/{thread_id}/atoms/{atom_index}")
async def delete_atom(thread_id: str, atom_index: int) -> JSONResponse:
    """Remove a rate atom by index from the current session's CIR document."""
    database_url = config.database_url
    if not database_url:
        return JSONResponse({"error": "Atom deletion requires Aurora persistence (DATABASE_URL not set)."}, status_code=501)
    try:
        import asyncpg, json as _json
        conn = await asyncpg.connect(database_url)
        try:
            # Read latest checkpoint for this thread
            row = await conn.fetchrow(
                "SELECT checkpoint FROM checkpoints WHERE thread_id = $1 ORDER BY checkpoint_id DESC LIMIT 1",
                thread_id,
            )
            if not row:
                return JSONResponse({"error": f"Session '{thread_id}' not found."}, status_code=404)
            checkpoint = _json.loads(row["checkpoint"])
            channel_values = checkpoint.get("channel_values", {})
            cir_document = channel_values.get("cir_document")
            if not cir_document or "atoms" not in cir_document:
                return JSONResponse({"error": "No CIR document in this session."}, status_code=404)
            atoms = cir_document["atoms"]
            if atom_index < 0 or atom_index >= len(atoms):
                return JSONResponse({"error": f"atom_index {atom_index} out of range (0–{len(atoms)-1})."}, status_code=400)
            atoms.pop(atom_index)
            cir_document["atoms"] = atoms
            channel_values["cir_document"] = cir_document
            checkpoint["channel_values"] = channel_values
            await conn.execute(
                "UPDATE checkpoints SET checkpoint = $1 WHERE thread_id = $2 AND checkpoint_id = (SELECT MAX(checkpoint_id) FROM checkpoints WHERE thread_id = $2)",
                _json.dumps(checkpoint), thread_id,
            )
        finally:
            await conn.close()
        return JSONResponse({"status": "ok", "thread_id": thread_id, "atom_index": atom_index, "atoms_remaining": len(atoms)})
    except Exception as exc:
        logger.exception("delete_atom failed")
        return JSONResponse({"error": str(exc)}, status_code=500)


# ---------------------------------------------------------------------------
# Session registry — POST /sessions, GET /sessions
# ---------------------------------------------------------------------------


class SessionUpsertRequest(BaseModel):
    thread_id: str
    user_id: str
    name: str
    user_name: str
    agent_type: str
    phase: str
    file_names: list[str] = []
    s3_keys: list[str] = []


@app.post("/sessions")
async def upsert_session(body: SessionUpsertRequest) -> JSONResponse:
    """Upsert a session row for frontend-driven persistence."""
    database_url = config.database_url
    if not database_url:
        return JSONResponse({"status": "ok", "persisted": False})
    from src.db.connection import execute_insert
    await execute_insert(
        """
        INSERT INTO sessions (thread_id, user_id, name, user_name, agent_type, phase, file_names, s3_keys)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        ON CONFLICT(thread_id) DO UPDATE SET
            name = EXCLUDED.name, user_name = EXCLUDED.user_name,
            agent_type = EXCLUDED.agent_type, phase = EXCLUDED.phase,
            file_names = EXCLUDED.file_names, s3_keys = EXCLUDED.s3_keys,
            updated_at = now()
        """,
        (body.thread_id, body.user_id, body.name, body.user_name,
         body.agent_type, body.phase, body.file_names, body.s3_keys),
    )
    return JSONResponse({"status": "ok", "persisted": True})


@app.get("/sessions")
async def list_sessions(user_id: str = "") -> JSONResponse:
    """List all sessions for a user, ordered by created_at DESC."""
    database_url = config.database_url
    if not database_url:
        return JSONResponse({"sessions": [], "source": "memory"})
    from src.db.connection import execute_query
    rows = await execute_query(
        """
        SELECT thread_id, user_id, name, user_name, agent_type, phase,
               file_names, s3_keys, created_at::text, updated_at::text
        FROM sessions
        WHERE user_id = $1
        ORDER BY created_at DESC
        """,
        (user_id,),
    )
    return JSONResponse({"sessions": rows, "source": "database"})


@app.get("/skill-drafts")
async def list_skill_drafts(status: str = "pending") -> JSONResponse:
    """List skill drafts from Aurora, filtered by status."""
    from src.db.connection import execute_query
    rows = await execute_query(
        """
        SELECT id::text, skill_name, action, patch_old, patch_new,
               full_content, trigger_patterns, rationale,
               source_thread_id, status, reviewer_notes,
               created_at::text, reviewed_at::text
        FROM skill_drafts
        WHERE status = $1
        ORDER BY created_at DESC
        """,
        (status,),
    )
    return JSONResponse({"drafts": rows})


@app.post("/skill-drafts/{draft_id}/approve")
async def approve_skill_draft(draft_id: str, reviewer_notes: str = "") -> JSONResponse:
    """Approve a skill draft — applies patch or creates file in references/."""
    from pathlib import Path
    from src.db.connection import execute_insert, execute_query
    from src.skills.skill_guard import validate_skill

    rows = await execute_query(
        "SELECT * FROM skill_drafts WHERE id = $1::uuid AND status = 'pending'",
        (draft_id,),
    )
    if not rows:
        return JSONResponse({"error": "Draft not found or already reviewed."}, status_code=404)

    draft = rows[0]
    references_dir = Path(__file__).resolve().parent / "src" / "skills" / "references"
    references_dir.mkdir(parents=True, exist_ok=True)
    skill_path = references_dir / f"{draft['skill_name']}.md"

    if draft["action"] == "patch":
        if not skill_path.exists():
            return JSONResponse(
                {"error": f"Skill file '{draft['skill_name']}.md' not found for patching."},
                status_code=404,
            )
        content = skill_path.read_text(encoding="utf-8")
        if draft["patch_old"] not in content:
            return JSONResponse(
                {"error": "patch_old string not found in current skill file. Skill may have changed."},
                status_code=409,
            )
        valid, reason = validate_skill(content.replace(draft["patch_old"], draft["patch_new"]))
        if not valid:
            return JSONResponse({"error": f"Post-patch validation failed: {reason}"}, status_code=422)
        content = content.replace(draft["patch_old"], draft["patch_new"], 1)
        skill_path.write_text(content, encoding="utf-8")

    elif draft["action"] == "create":
        valid, reason = validate_skill(draft["full_content"])
        if not valid:
            return JSONResponse({"error": f"Validation failed: {reason}"}, status_code=422)
        skill_path.write_text(draft["full_content"], encoding="utf-8")

    await execute_insert(
        """
        UPDATE skill_drafts
        SET status = 'approved', reviewer_notes = $1, reviewed_at = now()
        WHERE id = $2::uuid
        """,
        (reviewer_notes, draft_id),
    )
    return JSONResponse({"status": "approved", "skill_name": draft["skill_name"]})


@app.post("/skill-drafts/{draft_id}/reject")
async def reject_skill_draft(draft_id: str, reviewer_notes: str = "") -> JSONResponse:
    """Reject a skill draft."""
    from src.db.connection import execute_insert
    await execute_insert(
        """
        UPDATE skill_drafts
        SET status = 'rejected', reviewer_notes = $1, reviewed_at = now()
        WHERE id = $2::uuid AND status = 'pending'
        """,
        (reviewer_notes, draft_id),
    )
    return JSONResponse({"status": "rejected", "draft_id": draft_id})


@app.delete("/skill-drafts/{draft_id}")
async def delete_skill_draft(draft_id: str) -> JSONResponse:
    """Delete a skill draft by ID."""
    from src.db.connection import execute_query, execute_insert
    rows = await execute_query(
        "SELECT id FROM skill_drafts WHERE id = $1::uuid",
        (draft_id,),
    )
    if not rows:
        return JSONResponse({"error": "Draft not found."}, status_code=404)
    await execute_insert(
        "DELETE FROM skill_drafts WHERE id = $1::uuid",
        (draft_id,),
    )
    return JSONResponse({"deleted": True, "draft_id": draft_id})


@app.delete("/user-preferences/{user_id}")
async def delete_user_preferences(user_id: str) -> JSONResponse:
    """Delete all preferences for a user."""
    from src.db.connection import execute_query, execute_insert
    rows = await execute_query(
        "SELECT user_id FROM user_preferences WHERE user_id = $1",
        (user_id,),
    )
    if not rows:
        return JSONResponse({"error": "User preferences not found."}, status_code=404)
    await execute_insert(
        "DELETE FROM user_preferences WHERE user_id = $1",
        (user_id,),
    )
    return JSONResponse({"deleted": True, "user_id": user_id})


@app.get("/skill-experiences")
async def list_skill_experiences(
    format_name: str = "", limit: int = 20
) -> JSONResponse:
    """List recent skill experiences (learning signal data)."""
    from src.db.connection import execute_query
    if format_name:
        rows = await execute_query(
            """
            SELECT id::text, thread_id, format_guess, corrections,
                   outcome, tool_call_count, user_id, created_at::text
            FROM skill_experiences
            WHERE format_guess = $1
            ORDER BY created_at DESC LIMIT $2
            """,
            (format_name, limit),
        )
    else:
        rows = await execute_query(
            """
            SELECT id::text, thread_id, format_guess, corrections,
                   outcome, tool_call_count, user_id, created_at::text
            FROM skill_experiences
            ORDER BY created_at DESC LIMIT $1
            """,
            (limit,),
        )
    return JSONResponse({"experiences": rows})


# ---------------------------------------------------------------------------
# Phase 3: Drift alerts
# ---------------------------------------------------------------------------


@app.get("/drift-alerts")
async def list_drift_alerts(resolved: bool = False) -> JSONResponse:
    """List drift alerts, optionally filtered by resolved status."""
    from src.db.connection import execute_query
    rows = await execute_query(
        """
        SELECT id::text, format_name, alert_type, severity,
               metric_value, metric_detail, resolved,
               created_at::text, resolved_at::text
        FROM drift_alerts
        WHERE resolved = $1
        ORDER BY
            CASE severity WHEN 'critical' THEN 0 WHEN 'warning' THEN 1 ELSE 2 END,
            created_at DESC
        LIMIT 50
        """,
        (resolved,),
    )
    return JSONResponse({"alerts": rows})


@app.post("/drift-alerts/{alert_id}/resolve")
async def resolve_drift_alert(alert_id: str) -> JSONResponse:
    """Mark a drift alert as resolved."""
    from src.db.connection import execute_insert
    await execute_insert(
        """
        UPDATE drift_alerts
        SET resolved = TRUE, resolved_at = now()
        WHERE id = $1::uuid AND resolved = FALSE
        """,
        (alert_id,),
    )
    return JSONResponse({"status": "resolved", "alert_id": alert_id})


@app.delete("/drift-alerts/{alert_id}")
async def delete_drift_alert(alert_id: str) -> JSONResponse:
    """Hard-delete a drift alert by ID (use for false positives)."""
    from src.db.connection import execute_insert
    try:
        await execute_insert(
            "DELETE FROM drift_alerts WHERE id = $1::uuid",
            (alert_id,),
        )
        return JSONResponse({"status": "ok", "id": alert_id})
    except Exception as exc:
        logger.exception("delete_drift_alert failed")
        return JSONResponse({"error": str(exc)}, status_code=500)


@app.delete("/skill-experiences/{experience_id}")
async def delete_skill_experience(experience_id: str) -> JSONResponse:
    """Delete a skill experience record by ID."""
    from src.db.connection import execute_insert
    try:
        await execute_insert(
            "DELETE FROM skill_experiences WHERE id = $1::uuid",
            (experience_id,),
        )
        return JSONResponse({"status": "ok", "id": experience_id})
    except Exception as exc:
        logger.exception("delete_skill_experience failed")
        return JSONResponse({"error": str(exc)}, status_code=500)


# ---------------------------------------------------------------------------
# Phase 3: Synthesis log
# ---------------------------------------------------------------------------


@app.get("/synthesis-log")
async def list_synthesis_log(format_name: str = "", limit: int = 20) -> JSONResponse:
    """List auto-synthesis events."""
    from src.db.connection import execute_query
    if format_name:
        rows = await execute_query(
            """
            SELECT id::text, format_name, cluster_summary,
                   draft_id::text, created_at::text
            FROM synthesis_log
            WHERE format_name = $1
            ORDER BY created_at DESC LIMIT $2
            """,
            (format_name, limit),
        )
    else:
        rows = await execute_query(
            """
            SELECT id::text, format_name, cluster_summary,
                   draft_id::text, created_at::text
            FROM synthesis_log
            ORDER BY created_at DESC LIMIT $1
            """,
            (limit,),
        )
    return JSONResponse({"synthesis_events": rows})


# ---------------------------------------------------------------------------
# Phase 3: User preferences
# ---------------------------------------------------------------------------


@app.get("/user-preferences")
async def list_user_preferences(limit: int = 20) -> JSONResponse:
    """List user preferences (per-user modeling data)."""
    from src.db.connection import execute_query
    rows = await execute_query(
        """
        SELECT id::text, user_id, display_name, preferred_formats,
               correction_style, session_count, last_seen_at::text, created_at::text
        FROM user_preferences
        ORDER BY session_count DESC LIMIT $1
        """,
        (limit,),
    )
    return JSONResponse({"users": rows})


@app.get("/user-preferences/{user_id}")
async def get_user_preferences(user_id: str) -> JSONResponse:
    """Get preferences for a specific user."""
    from src.db.connection import execute_query
    rows = await execute_query(
        """
        SELECT id::text, user_id, display_name, preferred_formats,
               correction_style, session_count, last_seen_at::text, created_at::text
        FROM user_preferences
        WHERE user_id = $1
        """,
        (user_id,),
    )
    if not rows:
        return JSONResponse({"error": f"User '{user_id}' not found."}, status_code=404)
    return JSONResponse({"user": rows[0]})


# ---------------------------------------------------------------------------
# Dev entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys, uvicorn

    # psycopg requires SelectorEventLoop on Windows (ProactorEventLoop not supported).
    # SelectorEventLoopPolicy was removed in Python 3.13 (SelectorEventLoop is the
    # default on Windows in 3.13+).
    if sys.platform == "win32":
        import asyncio
        if hasattr(asyncio, "SelectorEventLoopPolicy"):
            asyncio.set_event_loop_policy(asyncio.SelectorEventLoopPolicy())

    uvicorn.run("main:app", host="0.0.0.0", port=8123, reload=True)
