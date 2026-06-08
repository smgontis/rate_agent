"""
Skill tools — let the LLM load rate extraction skills on demand.

list_skills() → scans references/ directory fresh on every call (sees new skills immediately)
load_skill(name) → reads the matching reference file and returns full markdown

Dynamic reload replaces the old static _SKILL_REGISTRY pattern so that skills
created or patched by the Skill Reviewer are visible without a process restart.
"""

from __future__ import annotations

import logging
from pathlib import Path

from langchain_core.tools import tool

logger = logging.getLogger(__name__)

SKILLS_DIR = Path(__file__).resolve().parent.parent.parent / "skills"
SKILL_MD = SKILLS_DIR / "SKILL.md"
REFERENCES_DIR = SKILLS_DIR / "references"
CONTEXT_MD = SKILLS_DIR / "CONTEXT.md"


def _scan_skills() -> dict[str, dict[str, str]]:
    """Scan references/ directory. Each .md file is a skill. Called on every list_skills()."""
    registry: dict[str, dict[str, str]] = {}
    if not REFERENCES_DIR.exists():
        return registry
    for md_file in sorted(REFERENCES_DIR.glob("*.md")):
        name = md_file.stem
        trigger_patterns = _extract_trigger_patterns(md_file)
        registry[name] = {"file": md_file.name, "trigger_patterns": trigger_patterns}
    return registry


def _extract_trigger_patterns(path: Path) -> str:
    """Read first 40 lines to find trigger_patterns in frontmatter or a Trigger heading."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()[:40]
    except OSError:
        return "See skill file for trigger patterns."
    for line in lines:
        lower = line.lower()
        if "trigger_patterns:" in lower or "trigger patterns:" in lower:
            _, _, value = line.partition(":")
            value = value.strip().strip('"').strip("'")
            if value:
                return value
        if lower.startswith("trigger") and ":" in line:
            _, _, value = line.partition(":")
            value = value.strip()
            if value:
                return value
    return "See skill file for trigger patterns."


def load_context() -> str:
    """Read CONTEXT.md (Layer 1 hot memory). Live signals are fetched by the LLM via list_drift_alerts / list_skill_drafts tools."""
    return CONTEXT_MD.read_text(encoding="utf-8") if CONTEXT_MD.exists() else ""


@tool
def list_skills() -> list[dict[str, str]]:
    """List all available rate extraction skills with their trigger patterns."""
    registry = _scan_skills()
    return [
        {"name": name, "trigger_patterns": info["trigger_patterns"]}
        for name, info in registry.items()
    ]


@tool
def load_skill(skill_name: str) -> str:
    """Load the full content of a rate extraction skill by name. Returns markdown."""
    registry = _scan_skills()
    entry = registry.get(skill_name)
    if not entry:
        available = ", ".join(registry.keys())
        return f"Unknown skill: '{skill_name}'. Available: {available}"

    ref_path = REFERENCES_DIR / entry["file"]
    if not ref_path.exists():
        return f"Skill file not found: {ref_path}"

    return ref_path.read_text(encoding="utf-8")
