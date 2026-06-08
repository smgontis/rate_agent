"""
Step 7: Phase enum drift detection.

Asserts that every Phase value defined in backend/src/agent/state.py is present
in the committed frontend/src/lib/phases.ts.

This is the belt-and-suspenders complement to `make check-phases`, which runs
scripts/generate_phases.py and checks git diff. This test catches the same drift
inside the normal pytest run without needing git or a subprocess.

Run: pytest tests/test_phase_sync.py -v
"""

from __future__ import annotations

from pathlib import Path


def test_all_phase_values_present_in_phases_ts():
    """Every Phase enum value in state.py must appear in frontend/src/lib/phases.ts."""
    from src.agent.state import Phase

    # Resolve frontend/src/lib/phases.ts relative to this file's location.
    # tests/ is at backend/tests/, so we go up two levels to the repo root.
    repo_root = Path(__file__).resolve().parents[2]
    phases_ts = repo_root / "frontend" / "src" / "lib" / "phases.ts"

    assert phases_ts.exists(), (
        f"frontend/src/lib/phases.ts not found at {phases_ts}. "
        "Run 'make generate-phases' to regenerate it."
    )

    content = phases_ts.read_text(encoding="utf-8")

    missing = [p.value for p in Phase if f'"{p.value}"' not in content]
    assert not missing, (
        f"Phase values missing from frontend/src/lib/phases.ts: {missing}. "
        "Run 'make generate-phases' and commit the result."
    )


def test_phases_ts_contains_no_extra_unknown_values():
    """phases.ts should only contain values that exist in the backend Phase enum."""
    import re
    from src.agent.state import Phase

    repo_root = Path(__file__).resolve().parents[2]
    phases_ts = repo_root / "frontend" / "src" / "lib" / "phases.ts"

    if not phases_ts.exists():
        return  # covered by the other test

    content = phases_ts.read_text(encoding="utf-8")

    # Extract all quoted string values from the PHASES array line
    array_match = re.search(r"export const PHASES = \[([^\]]+)\]", content)
    if not array_match:
        return  # file format unexpected — let the other test catch it

    raw_values = re.findall(r'"([^"]+)"', array_match.group(1))
    known = {p.value for p in Phase}
    extra = [v for v in raw_values if v not in known]

    assert not extra, (
        f"phases.ts contains values not in the backend Phase enum: {extra}. "
        "Remove them or add them to Phase in backend/src/agent/state.py."
    )
