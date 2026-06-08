"""
Canonical Intermediate Representation (CIR) for extracted insurance rates.

All source formats (PDF, Excel, carrier-specific) are coerced into these
models before LifePRO CSV rendering or validation.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class Severity(str, Enum):
    WARNING = "warning"
    ERROR = "error"


class ValidationFlag(BaseModel):
    reason: str
    severity: Severity


class SchemaType(str, Enum):
    AGE_DURATION = "age_duration"
    ATTAINED_AGE = "attained_age"
    DECLARED_INTEREST = "declared_interest"


class RateAtom(BaseModel):
    """Single extracted rate record, covering all three LifePRO output schemas.

    Fields are schema-selective:
      AGE_DURATION:       rate_id, rate_type, age, gender, band, uw_class, duration, rate
      ATTAINED_AGE:       rate_id, rate_type, gender, band, uw_class, age, rate
      DECLARED_INTEREST:  rate_id, rate_type, rule, effective_date, start_date,
                          declared_rate, investment_code, rate_duration_period_code,
                          duration, multiplier
    """

    schema_type: SchemaType
    rate_id: str
    rate_type: str

    # Age-Duration and Attained/Issue Age
    age: Optional[int] = None
    gender: Optional[str] = None
    band: Optional[int] = None
    uw_class: Optional[str] = None
    rate: Optional[float] = None

    # Age-Duration only (also present in Declared Interest)
    duration: Optional[int] = None

    # Declared Interest
    rule: Optional[int] = None
    effective_date: Optional[str] = None  # YYYYMMDD string per LifePRO convention
    start_date: Optional[str] = None
    declared_rate: Optional[float] = None
    investment_code: Optional[str] = None
    rate_duration_period_code: Optional[str] = None
    multiplier: Optional[float] = None

    # Nullable provenance link to ProvenanceSidecar record (Unit 4).
    # Null means provenance is unavailable for this atom.
    provenance_id: Optional[str] = None

    validation_flags: list[ValidationFlag] = Field(default_factory=list)


class CIRDocument(BaseModel):
    """Wrapper holding all extracted atoms for a single source document."""

    atoms: list[RateAtom] = Field(default_factory=list)

    # Document-level metadata
    source_file: str
    extraction_timestamp: datetime
    carrier_config_name: Optional[str] = None
    overall_confidence_score: Optional[float] = None  # 0–100
