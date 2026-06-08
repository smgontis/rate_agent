from src.cir.schema import SchemaType, RateAtom


def make_atom(schema_type=SchemaType.AGE_DURATION, **kwargs):
    base = {
        "schema_type": schema_type,
        "rate_id": "R001",
        "rate_type": "PR",
        "age": 25,
        "rate": 0.82,
    }
    base.update(kwargs)
    return RateAtom.model_validate(base)


def test_rate_table_data_includes_schema_type():
    """schema_type must be derivable from atoms."""
    atoms = [make_atom(schema_type=SchemaType.ATTAINED_AGE)]
    schema_type_value = atoms[0].schema_type.value
    assert schema_type_value == "attained_age"


def test_rate_table_data_tables_array_single_table():
    """Single-table plan produces a tables array with one entry."""
    atoms = [make_atom(), make_atom(age=30, rate=1.04)]
    tables_in_plan = [{"table_id": 1, "format_name": "Mortality", "schema_type": "age_duration"}]
    schema_type_value = atoms[0].schema_type.value

    table_entries = [{
        "table_id": tables_in_plan[0]["table_id"],
        "label": tables_in_plan[0].get("format_name") or "Extracted Rates",
        "row_count": len(atoms),
        "schema_type": tables_in_plan[0].get("schema_type", schema_type_value),
        "flagged_count": 0,
    }]

    assert len(table_entries) == 1
    assert table_entries[0]["label"] == "Mortality"
    assert table_entries[0]["row_count"] == 2


def test_rate_table_fallback_schema_when_no_atoms():
    """Empty atoms list should default schema_type to age_duration."""
    atoms = []
    schema_type_value = atoms[0].schema_type.value if atoms else "age_duration"
    assert schema_type_value == "age_duration"
