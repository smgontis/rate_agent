"""
Background Skill Reviewer — fires after session completion.

Hermes pattern: autonomous skill creation/patching without blocking the main loop.
Reviews the session's HITL corrections and tool call patterns.
If corrections were made or a non-trivial approach was used, proposes a skill
patch or new skill via the skill_drafts table.

Runs as a standalone LLM call with skill tools only — NOT inside the main graph.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from src.config import config as app_config
from src.db.connection import execute_query

logger = logging.getLogger(__name__)

SKILL_REVIEWER_PROMPT = """\
You are a background skill reviewer for an insurance rate extraction agent.
Your job is to review a completed session and decide if any skills need updating.

## Session Summary
{session_summary}

## Past Experiences for This Format
{past_experiences}

## Current Skills Available
{skills_list}

## Your Decision Process

1. Was a user correction made during HITL? (ALWAYS consider a skill update)
2. Did the correction reveal something the current skill gets wrong or omits?
3. Is there a pattern — has this same correction happened in past sessions?

## Actions You Can Take

If an existing skill needs updating:
- Call patch_skill_draft(skill_name=..., old_string=..., new_string=..., rationale=...)
- ONLY pass the specific line that changed. NEVER rewrite the full skill.

If the session used a format no existing skill covers:
- Call create_skill_draft(skill_name=..., full_content=..., trigger_patterns=[...], rationale=...)

If the session was routine (no corrections, known format handled correctly):
- Do nothing. Just respond with "No skill updates needed."

## Insurance Safety Rules
- Never embed actual rate values (numbers with 4+ decimal places) in skills
- Never include Rate IDs or carrier codes
- Skills must be format rules only: column positions, header patterns, transforms
"""


async def run_skill_reviewer(session_summary: dict[str, Any]) -> None:
    """
    Invoke the Skill Reviewer as a background LLM call after session completion.

    This runs outside the main LangGraph loop — it's a separate, non-blocking
    call that only has access to patch_skill_draft, create_skill_draft, list_skills, and load_skill.
    """
    try:
        format_guess = session_summary.get("format_guess", "unknown")
        corrections_made = session_summary.get("corrections_made", 0)

        tool_call_count = session_summary.get("tool_call_count", 0)
        is_complex = tool_call_count >= 5
        if corrections_made == 0 and session_summary.get("outcome") == "exported" and not is_complex:
            logger.info("Skill reviewer: simple clean session (no corrections, <5 tool calls), skipping")
            return
        if corrections_made == 0 and is_complex:
            logger.info(
                "Skill reviewer: complex successful session (%d tool calls) — reviewing for skill capture",
                tool_call_count,
            )

        from langchain_aws import ChatBedrockConverse
        from langchain_core.messages import HumanMessage, SystemMessage

        from src.agent.tools.agent_tools import create_skill_draft, patch_skill_draft
        from src.agent.tools.skill_tools import list_skills, load_skill

        past_rows = await execute_query(
            """
            SELECT corrections, outcome, created_at::text
            FROM skill_experiences
            WHERE format_guess = $1 AND outcome = 'corrected'
            ORDER BY created_at DESC LIMIT 5
            """,
            (format_guess,),
        )
        past_experiences = json.dumps(past_rows, indent=2, default=str) if past_rows else "None found."

        skills_list_data = list_skills.invoke({})
        skills_text = "\n".join(
            f"- {s['name']}: {s['trigger_patterns']}" for s in skills_list_data
        )

        prompt = SKILL_REVIEWER_PROMPT.format(
            session_summary=json.dumps(session_summary, indent=2, default=str),
            past_experiences=past_experiences,
            skills_list=skills_text,
        )

        tools = [patch_skill_draft, create_skill_draft, list_skills, load_skill]
        llm = ChatBedrockConverse(
            model_id=app_config.bedrock_model_id,
            region_name=app_config.aws_default_region,
        )
        llm_with_tools = llm.bind_tools(tools)

        messages = [
            SystemMessage(content=prompt),
            HumanMessage(content="Review this session and decide if any skill updates are needed."),
        ]

        tools_by_name = {t.name: t for t in tools}

        for _round in range(5):
            response = await llm_with_tools.ainvoke(messages)
            messages.append(response)

            if not response.tool_calls:
                logger.info("Skill reviewer finished: %s", response.content[:200])
                return

            for tc in response.tool_calls:
                tool_fn = tools_by_name.get(tc["name"])
                if tool_fn:
                    try:
                        result = await tool_fn.ainvoke(tc["args"])
                        from langchain_core.messages import ToolMessage
                        messages.append(ToolMessage(content=str(result), tool_call_id=tc["id"]))
                    except Exception as e:
                        from langchain_core.messages import ToolMessage
                        messages.append(ToolMessage(content=f"Error: {e}", tool_call_id=tc["id"]))

        logger.info("Skill reviewer: hit max rounds (5)")

    except Exception:
        logger.exception("Skill reviewer failed (non-fatal, session unaffected)")
