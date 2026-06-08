"""
Basic LifePRO column conformance validation rules (Unit 8).

Rules applied to every RateAtom:
  1. rate_type must be a non-empty string.
  2. For AGE_DURATION / ATTAINED_AGE atoms, rate must be a float > 0.
  3. For DECLARED_INTEREST atoms, declared_rate must be a float > 0.
  4. schema_type must be one of the three known values (enforced by Pydantic,
     so checked here only for belt-and-suspenders).
"""

from __future__ import annotations

from typing import Any

from src.cir.schema import RateAtom, SchemaType, Severity, ValidationFlag


def validate_atoms(
    atoms: list[RateAtom],
) -> list[tuple[int, list[ValidationFlag]]]:
    """
    Run conformance checks on every atom.

    Returns
    -------
    List of (atom_index, [ValidationFlag, ...]) for atoms that failed at
    least one rule.  Atoms that pass all rules are omitted.
    """
    results: list[tuple[int, list[ValidationFlag]]] = []

    for idx, atom in enumerate(atoms):
        flags = _check_atom(atom)
        if flags:
            results.append((idx, flags))

    return results


def _check_atom(atom: RateAtom) -> list[ValidationFlag]:
    flags: list[ValidationFlag] = []

    # Rule 1: rate_type non-empty
    if not atom.rate_type or not atom.rate_type.strip():
        flags.append(
            ValidationFlag(
                reason="rate_type is empty or missing",
                severity=Severity.ERROR,
            )
        )

    # Rule 2: rate value for AGE_DURATION / ATTAINED_AGE
    if atom.schema_type in (SchemaType.AGE_DURATION, SchemaType.ATTAINED_AGE):
        if atom.rate is None:
            flags.append(
                ValidationFlag(
                    reason="rate is required for AGE_DURATION/ATTAINED_AGE schema",
                    severity=Severity.ERROR,
                )
            )
        elif not isinstance(atom.rate, (int, float)) or atom.rate < 0 or atom.rate > 1.0:
            flags.append(
                ValidationFlag(
                    reason="rate value must be a float between 0 (inclusive) and 1 (inclusive)",
                    severity=Severity.ERROR,
                )
            )

    # Rule 3: declared_rate for DECLARED_INTEREST
    if atom.schema_type == SchemaType.DECLARED_INTEREST:
        if atom.declared_rate is None:
            flags.append(
                ValidationFlag(
                    reason="declared_rate is required for DECLARED_INTEREST schema",
                    severity=Severity.ERROR,
                )
            )
        elif not isinstance(atom.declared_rate, (int, float)) or atom.declared_rate <= 0:
            flags.append(
                ValidationFlag(
                    reason="declared_rate value is not a positive float",
                    severity=Severity.ERROR,
                )
            )

    return flags
