"""
Skill Draft Applier — applies approved skill_drafts to the references/ directory.

Runs as a background task via post_session.py. Picks up any 'approved' drafts
that have not yet been applied (applied_at IS NULL).
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from src.db.connection import execute_insert, execute_query
from src.skills.skill_guard import validate_skill

logger = logging.getLogger(__name__)

_REFERENCES_DIR = Path(__file__).resolve().parent.parent / "skills" / "references"


async def apply_approved_drafts(session_summary: dict[str, Any]) -> None:
    """Pick up approved-but-unapplied skill drafts and write them to disk."""
    try:
        rows = await execute_query(
            """
            SELECT id::text, skill_name, action, patch_old, patch_new, full_content
            FROM skill_drafts
            WHERE status = 'approved' AND applied_at IS NULL
            ORDER BY reviewed_at ASC
            LIMIT 10
            """,
        )
        for draft in rows:
            await _apply_draft(draft)
    except Exception:
        logger.exception("apply_approved_drafts failed (non-fatal)")


async def _apply_draft(draft: dict) -> None:
    draft_id = draft["id"]
    skill_name = draft["skill_name"]
    skill_path = _REFERENCES_DIR / f"{skill_name}.md"
    _REFERENCES_DIR.mkdir(parents=True, exist_ok=True)

    try:
        if draft["action"] == "patch":
            if not skill_path.exists():
                logger.warning("Skill file '%s.md' not found for patch draft %s — skipping", skill_name, draft_id)
                return
            content = skill_path.read_text(encoding="utf-8")
            if draft["patch_old"] not in content:
                logger.warning("patch_old not found in '%s.md' for draft %s — skipping", skill_name, draft_id)
                return
            updated = content.replace(draft["patch_old"], draft["patch_new"], 1)
            valid, reason = validate_skill(updated)
            if not valid:
                logger.warning("Post-patch validation failed for draft %s: %s — skipping", draft_id, reason)
                return
            skill_path.write_text(updated, encoding="utf-8")

        elif draft["action"] == "create":
            valid, reason = validate_skill(draft["full_content"])
            if not valid:
                logger.warning("Validation failed for create draft %s: %s — skipping", draft_id, reason)
                return
            skill_path.write_text(draft["full_content"], encoding="utf-8")

        await execute_insert(
            "UPDATE skill_drafts SET applied_at = now() WHERE id = $1::uuid",
            (draft_id,),
        )
        logger.info("Applied skill draft %s (%s %s)", draft_id, draft["action"], skill_name)

    except Exception:
        logger.exception("Failed to apply draft %s", draft_id)
