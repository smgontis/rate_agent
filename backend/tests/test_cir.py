"""Tests for CIR schema (Unit 1)."""

from datetime import datetime

import pytest
from pydantic import ValidationError

from src.cir.schema import (
    CIRDocument,
    RateAtom,
    SchemaType,
    Severity,
    ValidationFlag,
)


def _age_duration_atom(**overrides) -> dict:
    base = {
        "schema_type": SchemaType.AGE_DURATION,
        "rate_id": "SAMPLEID",
        "rate_type": "CV",
        "age": 45,
        "gender": "M",
        "band": 1,
        "uw_class": "S",
        "duration": 1,
        "rate": 0.0694,
    }
    return {**base, **overrides}


def _document(atoms: list[dict], **meta) -> CIRDocument:
    defaults = {
        "source_file": "Navigator 1 2 3 Rate Card 5.3.25.pdf",
        "extraction_timestamp": datetime(2026, 4, 21, 12, 0, 0),
        "carrier_config_name": "navigator",
        "overall_confidence_score": 85.0,
    }
    return CIRDocument(
        atoms=[RateAtom.model_validate(a) for a in atoms],
        **{**defaults, **meta},
    )


# ---------------------------------------------------------------------------
# Happy path: Age-Duration round-trip
# ---------------------------------------------------------------------------

def test_age_duration_round_trip():
    """Construct, serialize, and deserialize a CIRDocument with Age-Duration atoms."""
    atoms = [
        _age_duration_atom(duration=d, rate=round(0.06 + d * 0.01, 4))
        for d in range(1, 6)
    ]
    doc = _document(atoms)

    serialized = doc.model_dump()
    restored = CIRDocument.model_validate(serialized)

    assert len(restored.atoms) == 5
    for original, roundtripped in zip(doc.atoms, restored.atoms):
        assert original.rate_id == roundtripped.rate_id
        assert original.age == roundtripped.age
        assert original.duration == roundtripped.duration
        assert original.rate == roundtripped.rate
        assert original.schema_type == SchemaType.AGE_DURATION


# ---------------------------------------------------------------------------
# Happy path: Declared Interest with FYP commission type
# ---------------------------------------------------------------------------

def test_declared_interest_fyp_round_trip():
    """Pathway FYP commission atoms use Declared Interest schema with investment_code."""
    atom_data = {
        "schema_type": SchemaType.DECLARED_INTEREST,
        "rate_id": "B0805IB07B",  # commission type + option encoded in Rate ID
        "rate_type": "A1",
        "rule": 0,
        "effective_date": "20000101",
        "start_date": "20230701",
        "declared_rate": 4.0,
        "investment_code": None,
        "rate_duration_period_code": "Y",
        "duration": 2,
        "multiplier": 1.0,
    }

    doc = _document([atom_data])
    serialized = doc.model_dump()
    restored = CIRDocument.model_validate(serialized)

    atom = restored.atoms[0]
    assert atom.schema_type == SchemaType.DECLARED_INTEREST
    assert atom.rate_id == "B0805IB07B"
    assert atom.declared_rate == 4.0
    assert atom.multiplier == 1.0
    assert atom.duration == 2


# ---------------------------------------------------------------------------
# Edge case: null provenance_id serializes without error
# ---------------------------------------------------------------------------

def test_null_provenance_id_serializes():
    atom = RateAtom.model_validate(_age_duration_atom(provenance_id=None))
    assert atom.provenance_id is None

    serialized = atom.model_dump()
    assert serialized["provenance_id"] is None

    restored = RateAtom.model_validate(serialized)
    assert restored.provenance_id is None


# ---------------------------------------------------------------------------
# Edge case: empty validation_flags list serializes correctly
# ---------------------------------------------------------------------------

def test_empty_validation_flags_serializes():
    atom = RateAtom.model_validate(_age_duration_atom())
    assert atom.validation_flags == []

    serialized = atom.model_dump()
    assert serialized["validation_flags"] == []

    restored = RateAtom.model_validate(serialized)
    assert restored.validation_flags == []


# ---------------------------------------------------------------------------
# Edge case: populated validation_flags round-trip
# ---------------------------------------------------------------------------

def test_validation_flags_round_trip():
    atom_data = _age_duration_atom(
        validation_flags=[
            {"reason": "rate value is not a positive float", "severity": Severity.ERROR},
            {"reason": "uw_class not in carrier config", "severity": Severity.WARNING},
        ]
    )
    atom = RateAtom.model_validate(atom_data)
    assert len(atom.validation_flags) == 2
    assert atom.validation_flags[0].severity == Severity.ERROR
    assert atom.validation_flags[1].severity == Severity.WARNING

    restored = RateAtom.model_validate(atom.model_dump())
    assert restored.validation_flags[0].reason == "rate value is not a positive float"


# ---------------------------------------------------------------------------
# Error path: missing required field raises ValidationError (not silent null)
# ---------------------------------------------------------------------------

def test_missing_required_field_raises():
    """rate_id is required; omitting it must raise a ValidationError."""
    with pytest.raises(ValidationError) as exc_info:
        RateAtom.model_validate({"schema_type": SchemaType.AGE_DURATION, "rate_type": "CV"})

    errors = exc_info.value.errors()
    field_names = [e["loc"][0] for e in errors]
    assert "rate_id" in field_names


# ---------------------------------------------------------------------------
# Verification: all three LifePRO schemas representable as valid CIRDocument
# ---------------------------------------------------------------------------

def test_all_three_schemas_representable():
    age_duration = _age_duration_atom()

    attained_age = {
        "schema_type": SchemaType.ATTAINED_AGE,
        "rate_id": "12347",
        "rate_type": "issue_age",
        "gender": "M",
        "band": 0,
        "uw_class": "S",
        "age": 25,
        "rate": 100.5,
    }

    declared_interest = {
        "schema_type": SchemaType.DECLARED_INTEREST,
        "rate_id": "SAMPLEID",
        "rate_type": "A1",
        "rule": 0,
        "effective_date": "20000101",
        "declared_rate": 4.0,
        "rate_duration_period_code": "Y",
        "duration": 2,
        "multiplier": 1.0,
    }

    doc = _document([age_duration, attained_age, declared_interest])
    assert len(doc.atoms) == 3
    assert doc.atoms[0].schema_type == SchemaType.AGE_DURATION
    assert doc.atoms[1].schema_type == SchemaType.ATTAINED_AGE
    assert doc.atoms[2].schema_type == SchemaType.DECLARED_INTEREST
