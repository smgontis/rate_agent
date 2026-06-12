"""
Tests for the LangGraph agent — Units 5 through 9.

Unit 5  — graph compiles, health route, AG-UI endpoint smoke test
Unit 6  — S3 tools (presigned PUT, verify_upload, presigned GET)
Unit 7  — plan generation, HITL confirmation, correction-loop cap
Unit 8  — extraction node (CIR build, validation, mid-extraction stop)
Unit 9  — export node (CSV generation, S3 upload, presigned download URL)
"""

from __future__ import annotations

import csv
import io
import os
from datetime import datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from moto import mock_aws
import boto3

# ---------------------------------------------------------------------------
# Helpers / fixtures
# ---------------------------------------------------------------------------

TEST_BUCKET = "test-input-bucket"
TEST_OUTPUT_BUCKET = "test-output-bucket"


@pytest.fixture(autouse=True)
def _aws_env(monkeypatch):
    """Point boto3 at moto's fake AWS and patch the config singleton bucket names."""
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("BUCKET_NAME", TEST_BUCKET)
    monkeypatch.setenv("OUTPUT_PREFIX", "output/")
    # AppConfig is a module-level singleton; patch its attributes so boto3 calls hit the
    # moto-mocked bucket rather than the real one read at import time from .env.
    from src.config import config as _config
    monkeypatch.setattr(_config, "bucket_name", TEST_BUCKET)
    monkeypatch.setattr(_config, "s3_outputs_prefix", "outputs")


def _make_cir_document(**overrides) -> dict[str, Any]:
    base = {
        "atoms": [
            {
                "schema_type": "age_duration",
                "rate_id": "SAMPLEID",
                "rate_type": "CV",
                "age": 45,
                "gender": "M",
                "band": 1,
                "uw_class": "S",
                "duration": 1,
                "rate": 0.0694,
                "provenance_id": None,
                "validation_flags": [],
            }
        ],
        "source_file": "Navigator.pdf",
        "extraction_timestamp": datetime(2026, 4, 21, 12, 0, 0).isoformat(),
        "carrier_config_name": "navigator",
        "overall_confidence_score": 85.0,
    }
    return {**base, **overrides}


# ===========================================================================
# Unit 5 — Graph skeleton, FastAPI health, AG-UI endpoint
# ===========================================================================


def test_graph_compiles_all_nodes():
    """Graph compiles without error and contains all expected nodes."""
    from src.agent.graph import graph

    nodes = list(graph.get_graph().nodes.keys())
    for expected in [
        "chat_node",
        "ingest_node",
        "plan_generation_node",
        "plan_clarification_hitl_node",
        "plan_confirmation_hitl_node",
        "extraction_node",
        "approval_hitl_node",
        "export_node",
        "start_over_node",
    ]:
        assert expected in nodes, f"Missing node: {expected}"


def test_health_route_returns_200():
    """GET /health returns 200 with status ok."""
    from fastapi.testclient import TestClient
    from main import app

    with TestClient(app) as client:
        resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_main_app_has_agui_endpoint():
    """The FastAPI app exposes POST / for AG-UI."""
    from main import app

    paths = [r.path for r in app.routes]
    assert "/" in paths


# ===========================================================================
# Unit 6 — S3 tools
# ===========================================================================


@mock_aws
def test_generate_presigned_put_url_returns_url_and_key():
    """generate_presigned_put_url returns an HTTPS URL and an S3 key with a UUID."""
    boto3.client("s3", region_name="us-east-1").create_bucket(Bucket=TEST_BUCKET)

    from src.agent.tools.s3 import generate_presigned_put_url

    url, s3_key = generate_presigned_put_url("test.pdf", "application/pdf", "thread-abc")

    assert url.startswith("https://") or url.startswith("http://")
    assert "test.pdf" in s3_key
    assert "/" in s3_key  # contains thread_id prefix


@mock_aws
def test_verify_upload_true_when_object_exists():
    """verify_upload returns True when the object exists in INPUT_BUCKET."""
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket=TEST_BUCKET)
    s3.put_object(Bucket=TEST_BUCKET, Key="uploads/test.pdf", Body=b"data")

    from src.agent.tools.s3 import verify_upload

    assert verify_upload("uploads/test.pdf") is True


@mock_aws
def test_verify_upload_raises_file_not_found_when_missing():
    """verify_upload raises FileNotFoundError (not boto ClientError) for missing keys."""
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket=TEST_BUCKET)

    from src.agent.tools.s3 import verify_upload

    with pytest.raises(FileNotFoundError):
        verify_upload("uploads/nonexistent.pdf")


@mock_aws
def test_upload_url_fastapi_route():
    """POST /upload-url with filename and content_type returns presignedPutUrl and s3Key."""
    boto3.client("s3", region_name="us-east-1").create_bucket(Bucket=TEST_BUCKET)

    from fastapi.testclient import TestClient
    from main import app

    with TestClient(app) as client:
        resp = client.post(
            "/upload-url",
            params={"filename": "rates.pdf", "content_type": "application/pdf", "thread_id": "thread-abc"},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert "presignedPutUrl" in body
    assert "s3Key" in body


@mock_aws
def test_upload_complete_fastapi_route_success():
    """POST /upload-complete returns 200 when the object exists."""
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket=TEST_BUCKET)
    s3.put_object(Bucket=TEST_BUCKET, Key="uploads/rates.pdf", Body=b"data")

    from fastapi.testclient import TestClient
    from main import app

    with TestClient(app) as client:
        resp = client.post(
            "/upload-complete",
            json={"s3_keys": ["uploads/rates.pdf"], "thread_id": "thread-123"},
        )
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@mock_aws
def test_upload_complete_fastapi_route_404_when_missing():
    """POST /upload-complete returns 404 when the object does not exist."""
    boto3.client("s3", region_name="us-east-1").create_bucket(Bucket=TEST_BUCKET)

    from fastapi.testclient import TestClient
    from main import app

    with TestClient(app) as client:
        resp = client.post(
            "/upload-complete",
            json={"s3_keys": ["uploads/missing.pdf"], "thread_id": "thread-123"},
        )
    assert resp.status_code == 404


@mock_aws
def test_upload_url_returns_correct_s3_key_format():
    """generate_presigned_put_url returns a key in '{thread_id}/inputs/{filename}' format."""
    boto3.client("s3", region_name="us-east-1").create_bucket(Bucket=TEST_BUCKET)

    from src.agent.tools.s3 import generate_presigned_put_url

    _, key = generate_presigned_put_url("rate-card.pdf", "application/pdf", "thread-xyz")

    assert key == "thread-xyz/inputs/rate-card.pdf"


@mock_aws
def test_upload_complete_accepts_pdf():
    """POST /upload-complete returns 200 when a PDF object exists in S3."""
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket=TEST_BUCKET)
    s3.put_object(Bucket=TEST_BUCKET, Key="thread-1/inputs/rate.pdf", Body=b"%PDF-1.4 fake")

    from fastapi.testclient import TestClient
    from main import app

    with TestClient(app) as client:
        resp = client.post(
            "/upload-complete",
            json={"s3_keys": ["thread-1/inputs/rate.pdf"], "thread_id": "thread-1"},
        )
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@mock_aws
def test_upload_complete_accepts_excel():
    """POST /upload-complete returns 200 when an Excel object exists in S3."""
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket=TEST_BUCKET)
    s3.put_object(Bucket=TEST_BUCKET, Key="thread-2/inputs/rates.xlsx", Body=b"PK fake xlsx")

    from fastapi.testclient import TestClient
    from main import app

    with TestClient(app) as client:
        resp = client.post(
            "/upload-complete",
            json={"s3_keys": ["thread-2/inputs/rates.xlsx"], "thread_id": "thread-2"},
        )
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@mock_aws
def test_upload_complete_returns_thread_id_in_response():
    """POST /upload-complete response body includes the threadId echoed back to frontend."""
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket=TEST_BUCKET)
    s3.put_object(Bucket=TEST_BUCKET, Key="thread-3/inputs/doc.pdf", Body=b"data")

    from fastapi.testclient import TestClient
    from main import app

    with TestClient(app) as client:
        resp = client.post(
            "/upload-complete",
            json={"s3_keys": ["thread-3/inputs/doc.pdf"], "thread_id": "thread-3"},
        )
    assert resp.status_code == 200
    assert resp.json()["threadId"] == "thread-3"


# ===========================================================================
# Unit 7 — Plan generation & HITL nodes
# ===========================================================================


@pytest.mark.asyncio
async def test_plan_generation_node_no_documents_routes_start_over():
    """plan_generation_node with no documents returns Command(goto=start_over_node)."""
    from src.agent.nodes.plan import plan_generation_node
    from langgraph.types import Command

    state = {
        "documents": [],
        "plan_correction_count": 0,
        "copilotkit": {},
    }
    config = MagicMock()
    config.__getitem__ = MagicMock(return_value={})

    with patch("src.agent.nodes.plan.copilotkit_emit_state", new_callable=AsyncMock):
        result = await plan_generation_node(state, config)

    assert isinstance(result, Command)
    assert result.goto == "start_over_node"
    assert result.update["phase"] == "error"


@pytest.mark.asyncio
async def test_plan_confirmation_confirmed_routes_to_extraction():
    """HITL responds 'confirmed' → Command goto extraction_node."""
    import json
    from src.agent.nodes.plan import plan_confirmation_hitl_node
    from langgraph.types import Command

    state = {
        "plan_correction_count": 0,
        "extraction_plan": {"tables": []},
        "copilotkit": {},
    }
    config = MagicMock()
    config.get.return_value = {}

    answer = json.dumps({"action": "confirmed"})
    with patch("src.agent.nodes.plan.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.plan.copilotkit_emit_message", new_callable=AsyncMock), \
         patch("src.agent.nodes.plan.copilotkit_interrupt", return_value=(answer, [])), \
         patch("src.agent.nodes.plan.capture_experience", new_callable=AsyncMock), \
         patch("src.agent.nodes.plan.upsert_user_preferences", new_callable=AsyncMock):
        result = await plan_confirmation_hitl_node(state, config)

    assert isinstance(result, Command)
    assert result.goto == "extraction_node"


@pytest.mark.asyncio
async def test_plan_confirmation_correction_increments_count():
    """HITL responds with correction text → goto plan_generation_node, count+1."""
    import json
    from src.agent.nodes.plan import plan_confirmation_hitl_node
    from langgraph.types import Command

    state = {
        "plan_correction_count": 2,
        "extraction_plan": {"tables": []},
        "copilotkit": {},
    }
    config = MagicMock()
    config.get.return_value = {}

    answer = json.dumps({"action": "corrections", "text": "Please fix column 3"})
    with patch("src.agent.nodes.plan.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.plan.copilotkit_emit_message", new_callable=AsyncMock), \
         patch("src.agent.nodes.plan.copilotkit_interrupt", return_value=(answer, [])), \
         patch("src.agent.nodes.plan.capture_experience", new_callable=AsyncMock):
        result = await plan_confirmation_hitl_node(state, config)

    assert isinstance(result, Command)
    assert result.goto == "plan_generation_node"
    assert result.update["plan_correction_count"] == 3


@pytest.mark.asyncio
async def test_plan_confirmation_cap_at_10_routes_start_over():
    """plan_correction_count >= 5 → goto start_over_node without calling interrupt."""
    from src.agent.nodes.plan import plan_confirmation_hitl_node
    from langgraph.types import Command

    state = {
        "plan_correction_count": 5,
        "extraction_plan": {"tables": []},
        "copilotkit": {},
    }
    config = MagicMock()

    with patch("src.agent.nodes.plan.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.plan.copilotkit_interrupt") as mock_interrupt:
        result = await plan_confirmation_hitl_node(state, config)

    mock_interrupt.assert_not_called()
    assert isinstance(result, Command)
    assert result.goto == "start_over_node"


# ===========================================================================
# Unit 8 — Extraction & validation
# ===========================================================================


def test_validate_atoms_clean_extraction():
    """validate_atoms returns empty list for atoms with no conformance issues."""
    from src.validation.rules import validate_atoms
    from src.cir.schema import RateAtom, SchemaType

    atoms = [
        RateAtom(
            schema_type=SchemaType.AGE_DURATION,
            rate_id="ID1",
            rate_type="CV",
            age=45,
            gender="M",
            band=1,
            uw_class="S",
            duration=1,
            rate=0.0694,
        )
    ]
    assert validate_atoms(atoms) == []


def test_validate_atoms_flags_non_positive_rate():
    """validate_atoms flags atoms where rate is not a positive float."""
    from src.validation.rules import validate_atoms
    from src.cir.schema import RateAtom, SchemaType

    atoms = [
        RateAtom(
            schema_type=SchemaType.AGE_DURATION,
            rate_id="ID1",
            rate_type="CV",
            age=45,
            gender="M",
            band=1,
            uw_class="S",
            duration=1,
            rate=-1.0,
        )
    ]
    flagged = validate_atoms(atoms)
    assert len(flagged) == 1
    idx, flags = flagged[0]
    assert idx == 0
    assert any("rate value" in f.reason for f in flags)


def test_validate_atoms_flags_rate_above_one():
    """validate_atoms flags atoms where rate > 1.0 (e.g. matrix pivot misread)."""
    from src.validation.rules import validate_atoms
    from src.cir.schema import RateAtom, SchemaType

    atoms = [
        RateAtom(
            schema_type=SchemaType.AGE_DURATION,
            rate_id="ID1",
            rate_type="PM",
            age=40,
            gender="Female",
            band=1,
            uw_class="S",
            duration=79,
            rate=79.0,
        )
    ]
    flagged = validate_atoms(atoms)
    assert len(flagged) == 1
    idx, flags = flagged[0]
    assert idx == 0
    assert any("rate value" in f.reason for f in flags)


def test_validate_atoms_all_flagged_still_completes():
    """200 atoms with invalid rates all get flagged; extraction still completes."""
    from src.validation.rules import validate_atoms
    from src.cir.schema import RateAtom, SchemaType

    atoms = [
        RateAtom(
            schema_type=SchemaType.AGE_DURATION,
            rate_id=f"ID{i}",
            rate_type="CV",
            age=45,
            gender="M",
            band=1,
            uw_class="S",
            duration=i,
            rate=-0.01,
        )
        for i in range(1, 201)
    ]
    flagged = validate_atoms(atoms)
    assert len(flagged) == 200


@pytest.mark.asyncio
async def test_extraction_node_error_sets_state():
    """If extraction_node raises internally, it returns phase=error without raising."""
    from src.agent.nodes.extract import extraction_node

    state = {
        "extraction_plan": {"tables": []},
        "parsed_doc": {},
        "copilotkit": {},
    }
    config = MagicMock()

    with patch("src.agent.nodes.extract.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.extract._run_extraction", new_callable=AsyncMock, side_effect=RuntimeError("boom")):
        result = await extraction_node(state, config)

    assert result["phase"] == "error"
    assert "boom" in result["error"]


@pytest.mark.asyncio
async def test_extraction_node_empty_cir_document_returns_error():
    """extraction_node returns phase=error (not ValidationError) when _run_extraction yields {}."""
    from src.agent.nodes.extract import extraction_node

    state = {"extraction_plan": {"tables": []}, "documents": [], "copilotkit": {}}
    cfg = MagicMock()

    with patch("src.agent.nodes.extract.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.extract._run_extraction", new_callable=AsyncMock, return_value=({}, {}, [])):
        result = await extraction_node(state, cfg)

    assert result["phase"] == "error"
    assert "no data" in result["error"].lower()


@pytest.mark.asyncio
async def test_extraction_node_none_cir_document_returns_error():
    """extraction_node returns phase=error when _run_extraction yields (None, {}, [])."""
    from src.agent.nodes.extract import extraction_node

    state = {"extraction_plan": {"tables": []}, "documents": [], "copilotkit": {}}
    cfg = MagicMock()

    with patch("src.agent.nodes.extract.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.extract._run_extraction", new_callable=AsyncMock, return_value=(None, {}, [])):
        result = await extraction_node(state, cfg)

    assert result["phase"] == "error"


@pytest.mark.asyncio
async def test_extraction_node_join_warnings_merged_into_flags():
    """join_warnings from _run_extraction are appended to validation_result flags."""
    from src.agent.nodes.extract import extraction_node

    state = {"extraction_plan": {"tables": []}, "documents": [], "copilotkit": {}}
    cfg = MagicMock()

    warn = [{"severity": "WARNING", "message": "join rule skipped: factor doc x not found"}]
    cir = _make_cir_document()

    with patch("src.agent.nodes.extract.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.extract.copilotkit_emit_tool_call", new_callable=AsyncMock), \
         patch("src.agent.nodes.extract._run_extraction", new_callable=AsyncMock, return_value=(cir, {}, warn)), \
         patch("src.agent.nodes.extract._validate_cir", return_value={"total_rows": 1, "flagged_count": 0, "flags": []}):
        result = await extraction_node(state, cfg)

    assert result["phase"] == "review_ready"
    merged = result["validation_result"]["flags"]
    assert any(f.get("severity") == "WARNING" for f in merged)


@pytest.mark.asyncio
async def test_apply_join_rule_pdf_path():
    """_apply_join_rule with factor_doc_type='pdf' calls get_table_rows and multiplies rates."""
    from src.agent.nodes.extract import _apply_join_rule
    from src.cir.schema import RateAtom, SchemaType

    atom = RateAtom(schema_type=SchemaType.AGE_DURATION, rate_id="X", rate_type="CV",
                    age=45, gender="M", band=1, uw_class="S", duration=1, rate=1.0)

    mock_rows_tool = AsyncMock()
    mock_rows_tool.ainvoke = AsyncMock(return_value=[{
        "type": "text",
        "text": '{"rows": [{"cells": [{"value": "45"}, {"value": "2.0"}]}]}'
    }])

    rule = {"factor_doc_id": "pdf-doc", "factor_table_id": 0, "factor_doc_type": "pdf",
            "join_key": "age", "operation": "multiply"}

    updated, warnings = await _apply_join_rule(
        rule, [atom], {"get_table_rows": mock_rows_tool}, session_id="s1"
    )

    assert len(warnings) == 0
    assert abs(updated[0].rate - 2.0) < 0.001


@pytest.mark.asyncio
async def test_apply_join_rule_excel_path():
    """_apply_join_rule with factor_doc_type='excel' calls read_data_from_excel and multiplies."""
    from src.agent.nodes.extract import _apply_join_rule
    from src.cir.schema import RateAtom, SchemaType

    atom = RateAtom(schema_type=SchemaType.AGE_DURATION, rate_id="X", rate_type="CV",
                    age=45, gender="M", band=1, uw_class="S", duration=1, rate=1.0)

    mock_excel_tool = AsyncMock()
    mock_excel_tool.ainvoke = AsyncMock(return_value=[{
        "type": "text",
        "text": '[{"Age": "45", "Factor": "3.0"}]'
    }])

    docs = [{"doc_id": "excel-doc", "type": "excel", "s3_key": "test.xlsx", "sheet_names": ["Factors"]}]
    rule = {"factor_doc_id": "excel-doc", "factor_table_id": 0, "factor_doc_type": "excel",
            "join_key": "age", "operation": "multiply"}

    updated, warnings = await _apply_join_rule(
        rule, [atom], {"read_data_from_excel": mock_excel_tool}, documents=docs
    )

    assert len(warnings) == 0
    assert abs(updated[0].rate - 3.0) < 0.001


@pytest.mark.asyncio
async def test_apply_join_rule_fallback_to_docs_by_id():
    """_apply_join_rule with no factor_doc_type falls back to docs_by_id to detect Excel."""
    from src.agent.nodes.extract import _apply_join_rule
    from src.cir.schema import RateAtom, SchemaType

    atom = RateAtom(schema_type=SchemaType.AGE_DURATION, rate_id="X", rate_type="CV",
                    age=45, gender="M", band=1, uw_class="S", duration=1, rate=1.0)

    mock_excel_tool = AsyncMock()
    mock_excel_tool.ainvoke = AsyncMock(return_value=[{
        "type": "text",
        "text": '[{"Age": "45", "Factor": "4.0"}]'
    }])

    # No factor_doc_type in rule — type comes from docs list
    docs = [{"doc_id": "excel-doc", "type": "excel", "s3_key": "test.xlsx", "sheet_names": ["Factors"]}]
    rule = {"factor_doc_id": "excel-doc", "factor_table_id": 0,
            "join_key": "age", "operation": "multiply"}

    updated, warnings = await _apply_join_rule(
        rule, [atom], {"read_data_from_excel": mock_excel_tool}, documents=docs
    )

    assert len(warnings) == 0
    assert abs(updated[0].rate - 4.0) < 0.001


@pytest.mark.asyncio
async def test_apply_join_rule_missing_factor_doc_warns():
    """_apply_join_rule returns WARNING and unchanged atoms when factor doc not in documents."""
    from src.agent.nodes.extract import _apply_join_rule
    from src.cir.schema import RateAtom, SchemaType

    atom = RateAtom(schema_type=SchemaType.AGE_DURATION, rate_id="X", rate_type="CV",
                    age=45, gender="M", band=1, uw_class="S", duration=1, rate=1.0)

    rule = {"factor_doc_id": "missing-doc", "factor_table_id": 0, "factor_doc_type": "excel",
            "join_key": "age", "operation": "multiply"}

    updated, warnings = await _apply_join_rule(
        rule, [atom], {"read_data_from_excel": AsyncMock()}, documents=[]
    )

    assert len(warnings) == 1
    assert warnings[0]["severity"] == "WARNING"
    assert updated[0].rate == 1.0  # unchanged


@pytest.mark.asyncio
async def test_apply_join_rule_missing_sheet_name_warns():
    """_apply_join_rule returns WARNING when sheet_names is empty and no factor_sheet_name."""
    from src.agent.nodes.extract import _apply_join_rule
    from src.cir.schema import RateAtom, SchemaType

    atom = RateAtom(schema_type=SchemaType.AGE_DURATION, rate_id="X", rate_type="CV",
                    age=45, gender="M", band=1, uw_class="S", duration=1, rate=1.0)

    docs = [{"doc_id": "excel-doc", "type": "excel", "s3_key": "test.xlsx", "sheet_names": []}]
    rule = {"factor_doc_id": "excel-doc", "factor_table_id": 0, "factor_doc_type": "excel",
            "join_key": "age", "operation": "multiply"}

    updated, warnings = await _apply_join_rule(
        rule, [atom], {"read_data_from_excel": AsyncMock()}, documents=docs
    )

    assert len(warnings) == 1
    assert warnings[0]["severity"] == "WARNING"
    assert updated[0].rate == 1.0  # unchanged


# ===========================================================================
# Unit 9 — Export: CSV generation, S3 upload, presigned URL
# ===========================================================================


def test_build_csv_age_duration_column_order():
    """_build_csv produces CSV with Age-Duration columns in LifePRO order."""
    from src.agent.nodes.export import _build_csv

    doc = _make_cir_document()
    csv_bytes, schema_type = _build_csv(doc)

    assert schema_type == "age_duration"
    reader = csv.DictReader(io.StringIO(csv_bytes.decode()))
    expected_cols = ["rate_id", "rate_type", "age", "gender", "band", "uw_class", "duration", "rate"]
    assert list(reader.fieldnames) == expected_cols

    rows = list(reader)
    assert len(rows) == 1
    assert rows[0]["rate_id"] == "SAMPLEID"
    assert rows[0]["rate"] == "0.0694"


@mock_aws
def test_export_node_happy_path():
    """export_node: approval → CSV → S3 → presigned URL → phase=exported."""
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket=TEST_BUCKET)  # config.bucket_name is patched to TEST_BUCKET

    from src.agent.nodes.export import export_node

    state = {
        "cir_document": _make_cir_document(),
        "validation_result": {"flagged_count": 0, "total_rows": 1, "flags": []},
        "copilotkit": {},
    }
    config = MagicMock()

    import asyncio

    async def run():
        with patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock):
            return await export_node(state, config)

    result = asyncio.get_event_loop().run_until_complete(run())

    assert result["phase"] == "exported"
    assert result["download_url"].startswith("https://") or result["download_url"].startswith("http://")
    assert result["output_s3_key"].endswith(".csv")


@mock_aws
def test_approval_hitl_approved_routes_export():
    """approval_hitl_node responds 'approved' → Command goto export_node."""
    from src.agent.nodes.export import approval_hitl_node
    from langgraph.types import Command

    state = {
        "validation_result": {"flagged_count": 0, "total_rows": 1},
        "copilotkit": {},
    }
    config = MagicMock()

    import asyncio

    async def run():
        with patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock), \
             patch("src.agent.nodes.export.copilotkit_emit_message", new_callable=AsyncMock), \
             patch("src.agent.nodes.export.copilotkit_interrupt", return_value=("approved", [])):
            return await approval_hitl_node(state, config)

    result = asyncio.get_event_loop().run_until_complete(run())

    assert isinstance(result, Command)
    assert result.goto == "export_node"
    assert result.update["phase"] == "approved"


@mock_aws
def test_approval_hitl_rejected_routes_review():
    """approval_hitl_node responds 'rejected' → Command goto plan_generation_node (Theme 1)."""
    from src.agent.nodes.export import approval_hitl_node
    from langgraph.types import Command

    state = {
        "validation_result": {"flagged_count": 0, "total_rows": 1},
        "copilotkit": {},
    }
    config = MagicMock()

    import asyncio

    async def run():
        with patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock), \
             patch("src.agent.nodes.export.copilotkit_emit_message", new_callable=AsyncMock), \
             patch("src.agent.nodes.export.copilotkit_interrupt", return_value=("rejected", [])):
            return await approval_hitl_node(state, config)

    result = asyncio.get_event_loop().run_until_complete(run())

    assert isinstance(result, Command)
    assert result.goto == "plan_generation_node"


@mock_aws
def test_export_node_s3_failure_sets_error():
    """If put_object raises, export_node returns phase=error with message."""
    from src.agent.nodes.export import export_node

    state = {
        "cir_document": _make_cir_document(),
        "validation_result": {"flagged_count": 0, "total_rows": 1, "flags": []},
        "copilotkit": {},
    }
    config = MagicMock()

    import asyncio
    from botocore.exceptions import ClientError

    async def run():
        with patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock), \
             patch("src.agent.nodes.export._upload_to_s3", side_effect=RuntimeError("S3 put_object failed")):
            return await export_node(state, config)

    result = asyncio.get_event_loop().run_until_complete(run())

    assert result["phase"] == "error"
    assert "Export failed" in result["error"]


def test_export_node_empty_cir_document_returns_error():
    """export_node with cir_document={} returns phase=error without raising ValidationError."""
    from src.agent.nodes.export import export_node

    state = {"cir_document": {}, "copilotkit": {}}
    cfg = MagicMock()

    import asyncio

    async def run():
        with patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock):
            return await export_node(state, cfg)

    result = asyncio.get_event_loop().run_until_complete(run())
    assert result["phase"] == "error"
    assert "no extraction data" in result["error"]


def test_export_node_none_cir_document_returns_error():
    """export_node with cir_document=None returns phase=error without raising."""
    from src.agent.nodes.export import export_node

    state = {"cir_document": None, "copilotkit": {}}
    cfg = MagicMock()

    import asyncio

    async def run():
        with patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock):
            return await export_node(state, cfg)

    result = asyncio.get_event_loop().run_until_complete(run())
    assert result["phase"] == "error"
    assert "no extraction data" in result["error"]


@mock_aws
def test_export_node_empty_atoms_proceeds():
    """export_node with source_file set but atoms=[] proceeds and writes header-only CSV."""
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket=TEST_BUCKET)

    from src.agent.nodes.export import export_node

    state = {
        "cir_document": _make_cir_document(atoms=[]),
        "copilotkit": {},
    }
    cfg = MagicMock()

    import asyncio

    async def run():
        with patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock):
            return await export_node(state, cfg)

    result = asyncio.get_event_loop().run_until_complete(run())
    assert result["phase"] == "exported"
    assert result.get("output_s3_key")


@mock_aws
def test_refresh_download_url_route():
    """POST /refresh-download-url regenerates a presigned URL for an existing key."""
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket=TEST_OUTPUT_BUCKET)
    s3.put_object(Bucket=TEST_OUTPUT_BUCKET, Key="output/test.csv", Body=b"data")

    from fastapi.testclient import TestClient
    from main import app

    with TestClient(app) as client:
        resp = client.post(
            "/refresh-download-url",
            params={"output_s3_key": "output/test.csv"},
        )
    assert resp.status_code == 200
    assert "downloadUrl" in resp.json()
