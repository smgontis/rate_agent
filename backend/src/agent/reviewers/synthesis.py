"""
Auto-Synthesis Clustering — Phase 3.

When 3+ similar corrections accumulate for the same format, automatically
generate a skill draft via the Skill Reviewer LLM. This surfaces repeated
mistakes that individual sessions couldn't fix alone.

Runs as a background task after the memory reviewer. No LLM call in the
clustering step itself — only the draft generation uses the LLM.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from src.config import config as _config
from src.db.connection import execute_insert, execute_query

logger = logging.getLogger(__name__)

SYNTHESIS_THRESHOLD = _config.synthesis_threshold
LOOKBACK_DAYS = 30


async def run_synthesis_check(session_summary: dict[str, Any]) -> None:
    """
    Check if any format has accumulated enough corrections to warrant
    an auto-synthesized skill draft.

    Called after every session via post_session hook.
    """
    try:
        clusters = await _find_correction_clusters()
        if not clusters:
            logger.info("Synthesis: no correction clusters above threshold")
            return

        for cluster in clusters:
            already_synthesized = await _already_synthesized(
                cluster["format_name"], cluster["experience_ids"]
            )
            if already_synthesized:
                continue

            logger.info(
                "Synthesis: found cluster for '%s' with %d corrections — generating draft",
                cluster["format_name"],
                cluster["correction_count"],
            )
            await _generate_synthesis_draft(cluster)

    except Exception:
        logger.exception("Synthesis check failed (non-fatal)")


async def _find_correction_clusters() -> list[dict]:
    """
    Find formats with 3+ unclustered corrections in the lookback window.

    Returns list of {format_name, correction_count, experience_ids, corrections}.
    """
    rows = await execute_query(
        """
        SELECT
            se.format_guess AS format_name,
            COUNT(*) AS correction_count,
            array_agg(se.id) AS experience_ids,
            json_agg(se.corrections) AS corrections_list
        FROM skill_experiences se
        LEFT JOIN synthesis_log sl ON se.id = ANY(sl.experience_ids)
        WHERE se.outcome = 'corrected'
          AND se.corrections != '{}'::jsonb
          AND se.created_at > now() - ($1 * interval '1 day')
          AND sl.id IS NULL
        GROUP BY se.format_guess
        HAVING COUNT(*) >= $2
        ORDER BY COUNT(*) DESC
        LIMIT 5
        """,
        (LOOKBACK_DAYS, SYNTHESIS_THRESHOLD),
    )

    clusters = []
    for row in rows:
        exp_ids = row.get("experience_ids", [])
        corrections_raw = row.get("corrections_list", [])
        corrections = []
        for c in corrections_raw:
            if isinstance(c, str):
                try:
                    corrections.append(json.loads(c))
                except (json.JSONDecodeError, TypeError):
                    corrections.append({"note": c})
            else:
                corrections.append(c)

        clusters.append({
            "format_name": row["format_name"],
            "correction_count": row["correction_count"],
            "experience_ids": exp_ids,
            "corrections": corrections,
        })
    return clusters


async def _already_synthesized(format_name: str, experience_ids: list) -> bool:
    """Check if these exact experiences were already used in a synthesis."""
    rows = await execute_query(
        """
        SELECT id FROM synthesis_log
        WHERE format_name = $1
          AND experience_ids @> $2::uuid[]
        LIMIT 1
        """,
        (format_name, experience_ids),
    )
    return bool(rows)


async def _generate_synthesis_draft(cluster: dict) -> None:
    """
    Use the Skill Reviewer LLM to generate a skill draft from clustered corrections.
    Records the synthesis in synthesis_log.
    """
    from langchain_aws import ChatBedrockConverse
    from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

    from src.agent.tools.agent_tools import create_skill_draft, patch_skill_draft
    from src.agent.tools.skill_tools import list_skills, load_skill

    corrections_text = json.dumps(cluster["corrections"], indent=2, default=str)
    skills_list_data = list_skills.invoke({})
    skills_text = "\n".join(
        f"- {s['name']}: {s['trigger_patterns']}" for s in skills_list_data
    )

    prompt = f"""\
You are reviewing {cluster['correction_count']} accumulated corrections for format '{cluster['format_name']}'.

## Corrections (from multiple sessions)
{corrections_text}

## Current Skills
{skills_text}

## Your Task
These corrections represent a PATTERN — multiple actuaries made the same fix.
1. Load the relevant skill using load_skill()
2. Identify what the skill gets wrong based on these repeated corrections
3. Propose a SINGLE targeted patch using patch_skill_draft(skill_name=..., old_string=..., new_string=..., ...)
4. If no existing skill covers this format, create a new one using create_skill_draft(...)

Rules:
- Never embed rate values, Rate IDs, or carrier codes
- Patch only the specific line that needs changing
- Your rationale should mention this is an auto-synthesis from {cluster['correction_count']} corrections
"""

    tools = [patch_skill_draft, create_skill_draft, list_skills, load_skill]
    from src.config import config
    llm = ChatBedrockConverse(
        model_id=config.bedrock_model_id,
        region_name=config.aws_default_region,
    )
    llm_with_tools = llm.bind_tools(tools)

    messages = [
        SystemMessage(content=prompt),
        HumanMessage(content="Synthesize these corrections into a skill update."),
    ]

    tools_by_name = {t.name: t for t in tools}
    draft_id = None

    for _round in range(5):
        response = await llm_with_tools.ainvoke(messages)
        messages.append(response)

        if not response.tool_calls:
            break

        for tc in response.tool_calls:
            tool_fn = tools_by_name.get(tc["name"])
            if tool_fn:
                try:
                    result = await tool_fn.ainvoke(tc["args"])
                    messages.append(ToolMessage(content=str(result), tool_call_id=tc["id"]))
                    if tc["name"] in ("patch_skill_draft", "create_skill_draft"):
                        draft_rows = await execute_query(
                            "SELECT id FROM skill_drafts ORDER BY created_at DESC LIMIT 1"
                        )
                        if draft_rows:
                            draft_id = draft_rows[0]["id"]
                except Exception as e:
                    messages.append(ToolMessage(content=f"Error: {e}", tool_call_id=tc["id"]))

    cluster_summary = f"Auto-synthesis from {cluster['correction_count']} corrections for '{cluster['format_name']}'"
    await execute_insert(
        """
        INSERT INTO synthesis_log (format_name, experience_ids, cluster_summary, draft_id)
        VALUES ($1, $2, $3, $4)
        """,
        (
            cluster["format_name"],
            cluster["experience_ids"],
            cluster_summary,
            draft_id,
        ),
    )
    logger.info(
        "Synthesis: created draft for '%s' from %d corrections (draft_id=%s)",
        cluster["format_name"],
        cluster["correction_count"],
        draft_id,
    )
