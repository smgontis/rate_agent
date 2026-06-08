"""Tests for schema_type field on TablePlanEntry."""
from src.agent.nodes.plan import TablePlanEntry


def test_table_plan_entry_has_schema_type():
    """Verify schema_type field can be set and retrieved."""
    entry = TablePlanEntry(table_id=1, doc_id="doc1", rate_type="PR", schema_type="attained_age")
    assert entry.rate_type == "PR"
    assert entry.schema_type == "attained_age"


def test_table_plan_entry_schema_type_defaults_to_age_duration():
    """Verify schema_type defaults to age_duration when not specified."""
    entry = TablePlanEntry(table_id=1, doc_id="doc1")
    assert entry.schema_type == "age_duration"


def test_table_plan_entry_rate_type_and_schema_type_independent():
    """Verify rate_type and schema_type are independent fields."""
    entry = TablePlanEntry(table_id=1, doc_id="doc1", rate_type="CV", schema_type="declared_interest")
    assert entry.rate_type == "CV"
    assert entry.schema_type == "declared_interest"
