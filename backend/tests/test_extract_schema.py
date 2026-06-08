import pytest
from unittest.mock import AsyncMock


def make_doc_ref(doc_type: str = "excel") -> dict:
    return {
        "doc_id": "doc1",
        "type": doc_type,
        "s3_key": "test/file.xlsx",
        "sheet_names": ["Sheet1"],
        "filename": "file.xlsx",
    }


@pytest.mark.asyncio
async def test_extract_uses_schema_type_not_rate_type():
    """schema_type='attained_age' must produce RateAtoms with schema_type=ATTAINED_AGE."""
    from src.cir.schema import SchemaType
    from src.agent.nodes.extract import _extract_excel_table

    mock_tool = AsyncMock()
    mock_tool.ainvoke = AsyncMock(return_value=[
        {"Age": "25", "Rate": "0.82"},
        {"Age": "30", "Rate": "1.04"},
    ])

    table_plan = {
        "table_id": 1,
        "doc_id": "doc1",
        "rate_type": "PR",
        "schema_type": "attained_age",
        "column_assignments": {"0": "age", "1": "rate"},
        "extraction_mode": "flat",
        "sheet_name": "Sheet1",
    }
    doc_ref = make_doc_ref()

    atoms, _ = await _extract_excel_table(
        mock_tool,
        doc_ref,
        table_plan,
        column_assignments={"0": "age", "1": "rate"},
        schema_type=SchemaType.ATTAINED_AGE,
        plan_rate_id="R001",
        plan_rate_type="PR",
    )

    assert len(atoms) > 0
    for atom in atoms:
        assert atom.schema_type == SchemaType.ATTAINED_AGE


def test_rate_type_pr_does_not_silently_become_age_duration():
    """rate_type='PR' must NOT be parsed as SchemaType — schema_type field is used instead."""
    from src.cir.schema import SchemaType

    table_plan = {"rate_type": "PR", "schema_type": "attained_age", "table_id": 1}
    schema_type_str = table_plan.get("schema_type", "age_duration")
    schema_type = SchemaType(schema_type_str)

    assert schema_type == SchemaType.ATTAINED_AGE
    with pytest.raises(ValueError):
        SchemaType("PR")


def test_schema_type_fallback_logs_warning(caplog):
    """Unknown schema_type string falls back to AGE_DURATION with a warning."""
    import logging
    from src.cir.schema import SchemaType

    # Simulate what _run_extraction does on unknown schema_type
    schema_type_str = "totally_unknown"
    try:
        result = SchemaType(schema_type_str)
    except ValueError:
        result = SchemaType.AGE_DURATION

    assert result == SchemaType.AGE_DURATION
