"""
chat_node — graph entry point.

Routes every incoming message:
  - s3_keys present, documents empty → Command(goto="ingest_node")  (first upload)
  - s3_keys present, documents populated → post-processing conversational LLM call
  - s3_keys empty → pre-upload conversational LLM call

This ensures:
- First upload triggers ingest → plan → extract pipeline as expected.
- After processing completes, chat messages get contextual LLM replies instead
  of re-triggering the full pipeline (which was causing phase regressions).
- Sessions without uploads still receive pre-upload guidance.
"""

from __future__ import annotations

import json
import logging
import re as _re
import time as _time
from copilotkit.langgraph import copilotkit_emit_state, copilotkit_emit_message
from typing import Optional

from src.logging_config import node_log, step_log

from langchain_aws import ChatBedrockConverse
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END
from langgraph.types import Command

from src.agent.state import AgentState
from src.config import config as app_config
from src.agent.prompts import PRE_UPLOAD_SYSTEM as _PRE_UPLOAD_SYSTEM
from src.agent.prompts.chat import build_post_processing_system as _build_post_processing_system

logger = logging.getLogger(__name__)

# Valid Bedrock cross-region inference profile IDs
_VALID_MODEL_IDS = {
    "us.anthropic.claude-sonnet-4-20250514-v1:0",
    "anthropic.claude-sonnet-4-6",
}


def _resolve_model_id(state_model_id: Optional[str]) -> str:
    """Return a valid Bedrock model ID, falling back to config default.

    Guards against stale checkpoint values (e.g. missing 'us.' prefix from
    before the model selector was added) that would cause ValidationException.
    """
    if state_model_id and state_model_id in _VALID_MODEL_IDS:
        return state_model_id
    return app_config.bedrock_model_id


_REUSE_PATTERNS = [
    r"apply\s+(?:same\s+)?plan\s+to\s+(.+)",
    r"use\s+(?:this|same)\s+plan\s+(?:for|on|to)\s+(.+)",
    r"same\s+plan\s+(?:for|on|to)?\s*(.+)",
    r"apply\s+plan\s+(?:to|on)\s+(.+)",
]


def _detect_plan_reuse_intent(text: str) -> Optional[str]:
    """Return the target sheet/product name if text is a plan reuse request."""
    lower = text.lower().strip()
    for pattern in _REUSE_PATTERNS:
        m = _re.search(pattern, lower)
        if m:
            return m.group(1).strip()
    return None


async def chat_node(
    state: AgentState, config: RunnableConfig
) -> Command:
    """Entry node: route or respond conversationally."""
    try:
        s3_keys = state.get("s3_keys", [])
        documents = state.get("documents", [])
        phase = state.get("phase", "idle")
        thread_id = config.get("configurable", {}).get("thread_id", "unknown")
        _chat_start = _time.perf_counter()

        logger.info(
            "chat_node entered: s3_keys=%d documents=%d phase=%s",
            len(s3_keys), len(documents), phase,
        )
        _non_empty = [k for k in ("s3_keys", "documents", "extraction_plan", "cir_document") if state.get(k)]
        node_log(logger, "node.enter", "chat_node", thread_id, phase=phase, input_summary=_non_empty)

        messages = list(state.get("messages", []))

        # Prevent infinite re-ingest loop when a previous ingest crashed.
        if phase == "error" and s3_keys and not documents:
            error_detail = state.get("error", "An error occurred during processing.")
            guidance = (
                f"The previous processing attempt failed: {error_detail}\n"
                "Please create a new session and re-upload your files."
            )
            node_log(logger, "node.exit", "chat_node", thread_id, phase=phase,
                     duration_ms=(_time.perf_counter() - _chat_start) * 1000,
                     output_summary=["goto:END", "error_guidance"])
            return Command(
                goto=END,
                update={"messages": [AIMessage(content=guidance)]},
            )

        # First-upload trigger: runs before the human-message guard so that a
        # fresh session with files but no chat history still enters the pipeline.
        # The guard below prevents re-triggering on reconnects because once ingest
        # completes, documents will be populated (so this branch won't match).
        if s3_keys and not documents:
            filenames = [k.split("/")[-1] for k in s3_keys]
            file_list = ", ".join(f'"{f}"' for f in filenames)
            n = len(s3_keys)
            ack = (
                f"I've received {n} file{'s' if n > 1 else ''}: {file_list}. "
                "Parsing now — I'll share what I find once it's ready."
            )
            # emit_message streams the bubble immediately during the run.
            # AIMessage in update writes it durably to the checkpoint so it
            # persists after the run ends and is visible on page reload.
            await copilotkit_emit_message(config, ack)
            logger.info("chat_node → ingest_node (first upload, %d files)", n)
            node_log(logger, "node.exit", "chat_node", thread_id, phase=phase,
                     duration_ms=(_time.perf_counter() - _chat_start) * 1000,
                     output_summary=["goto:ingest_node"])
            return Command(
                goto="ingest_node",
                update={"messages": [AIMessage(content=ack)]},
            )

        # Intent routing: documents parsed, no extraction plan yet, user sent extraction intent.
        # Captures the user's free-form message (e.g. "Get COI rates from Table 1") and routes
        # directly to plan_generation_node, bypassing the removed pre_plan_hitl_node form.
        extraction_plan = state.get("extraction_plan")
        if documents and not extraction_plan and messages and isinstance(messages[-1], HumanMessage):
            user_intent = messages[-1].content
            if isinstance(user_intent, list):
                user_intent = " ".join(
                    b.get("text", "") if isinstance(b, dict) else str(b) for b in user_intent
                )
            user_intent = str(user_intent).strip()
            logger.info("chat_node → plan_generation_node (user intent: %.80s)", user_intent)
            # Emit a new AI message so CopilotKit creates a fresh message node for turn 2.
            # Without this, plan generation content (steps, plan card, rate table) has no
            # turn-2 anchor and gets incorrectly attached to turn 1's assistant message.
            ack = AIMessage(content="Got it — analysing the documents and building an extraction plan…")
            ui: dict = {
                "phase": "plan_generating",
                "progress_message": "Building extraction plan…",
            }
            await copilotkit_emit_state(config, ui)
            node_log(logger, "node.exit", "chat_node", thread_id, phase="plan_generating",
                     duration_ms=(_time.perf_counter() - _chat_start) * 1000,
                     output_summary=["goto:plan_generation_node", f"intent:{user_intent[:40]}"])
            return Command(
                goto="plan_generation_node",
                update={
                    "pre_plan_user_intent": {"raw_intent": user_intent},
                    "messages": [ack],
                },
            )

        # Plan reuse: user wants to apply the same plan to a different sheet
        if extraction_plan and documents:
            last_human = next(
                (m for m in reversed(messages) if isinstance(m, HumanMessage)), None
            )
            if last_human:
                raw = last_human.content
                if isinstance(raw, list):
                    raw = " ".join(
                        b.get("text", "") if isinstance(b, dict) else str(b) for b in raw
                    )
                reuse_target = _detect_plan_reuse_intent(str(raw).strip())
                if reuse_target:
                    node_log(logger, "node.exit", "chat_node", thread_id, phase=phase,
                             duration_ms=(_time.perf_counter() - _chat_start) * 1000,
                             output_summary=["goto:plan_reuse_hitl_node", f"target:{reuse_target}"])
                    return Command(
                        goto="plan_reuse_hitl_node",
                        update={"reuse_target_sheet": reuse_target},
                    )

        # Post-export re-work: correction message after export re-routes to plan_generation_node
        # If the user sends a new message after export (or approved/review_ready phases),
        # treat it as a correction and re-run plan generation with the correction.
        post_rework_phases = {"exported", "review_ready", "approved"}
        if phase in post_rework_phases and documents and extraction_plan:
            if messages and isinstance(messages[-1], HumanMessage):
                last_human = messages[-1]
                raw = last_human.content
                if isinstance(raw, list):
                    raw = " ".join(
                        b.get("text", "") if isinstance(b, dict) else str(b) for b in raw
                    )
                correction_text = str(raw).strip()
                if correction_text:
                    await copilotkit_emit_message(
                        config,
                        f"Got it — re-running extraction with your corrections: *{correction_text}*",
                    )
                    logger.info("chat_node → plan_generation_node (post-export correction: %.80s)", correction_text)
                    node_log(logger, "node.exit", "chat_node", thread_id, phase="plan_generating",
                             duration_ms=(_time.perf_counter() - _chat_start) * 1000,
                             output_summary=["goto:plan_generation_node", "post_export_correction"])
                    return Command(
                        goto="plan_generation_node",
                        update={
                            "phase": "plan_generating",
                            "extraction_plan": {
                                **extraction_plan,
                                "pending_correction": correction_text,
                            },
                        },
                    )

        # Guard: only respond when the last message is a HumanMessage.
        # On page load / reconnect, CopilotKit fires agent/run with the full thread
        # history; without this guard the LLM would reply again to an already-answered message.
        if not messages:
            logger.info("chat_node → END (no messages)")
            node_log(logger, "node.exit", "chat_node", thread_id, phase=phase,
                     duration_ms=(_time.perf_counter() - _chat_start) * 1000,
                     output_summary=["goto:END", "no_messages"])
            return Command(goto=END)
        if not isinstance(messages[-1], HumanMessage):
            logger.info("chat_node → END (last message is not HumanMessage — reconnect replay)")
            node_log(logger, "node.exit", "chat_node", thread_id, phase=phase,
                     duration_ms=(_time.perf_counter() - _chat_start) * 1000,
                     output_summary=["goto:END", "reconnect_replay"])
            return Command(goto=END)

        logger.info("chat_node: responding conversationally (documents=%s)", bool(documents))

        model_id = _resolve_model_id(state.get("model_id"))
        llm = ChatBedrockConverse(
            model_id=model_id,
            region_name=app_config.aws_default_region,
        )

        if documents:
            # Post-processing: respond conversationally with extracted data context.
            cir_document = state.get("cir_document")
            cir_context = ""
            if cir_document:
                try:
                    cir_context = "Extracted data summary:\n" + json.dumps(cir_document, indent=2)[:3000]
                except Exception:
                    cir_context = ""
            current_phase = phase if phase != "idle" else "exported"
            system_prompt = _build_post_processing_system(
                cir_context=cir_context,
                phase=current_phase,
                extraction_plan=state.get("extraction_plan"),
            )
            # Use only the last few messages to keep context manageable
            recent_messages = messages[-10:]
            invoke_messages = [SystemMessage(content=system_prompt)] + recent_messages
        else:
            # Pre-upload: guidance reply. Include recent history so the LLM can
            # distinguish a fresh greeting from a follow-up question and respond
            # accordingly, rather than always producing a scripted welcome.
            system_prompt = _PRE_UPLOAD_SYSTEM
            current_phase = "idle"
            invoke_messages = [SystemMessage(content=system_prompt)] + messages[-6:]

        content_parts = []
        _llm_start = _time.perf_counter()
        async for chunk in llm.astream(invoke_messages):
            part = chunk.content
            if isinstance(part, list):
                for block in part:
                    if isinstance(block, dict):
                        content_parts.append(block.get("text", ""))
                    else:
                        content_parts.append(str(block))
            elif part:
                content_parts.append(str(part))

        content = "".join(content_parts)
        step_log(logger, "chat_node", thread_id, "llm", "bedrock_stream",
                 duration_ms=(_time.perf_counter() - _llm_start) * 1000)
        ai_message = AIMessage(content=content)

        logger.info("chat_node: LLM responded (%d chars) via streaming", len(content))
        ui: dict = {"phase": current_phase}
        if state.get("render_extraction_plan"):
            ui["render_extraction_plan"] = state["render_extraction_plan"]
        await copilotkit_emit_state(config, ui)

        node_log(logger, "node.exit", "chat_node", thread_id, phase=current_phase,
                 duration_ms=(_time.perf_counter() - _chat_start) * 1000,
                 output_summary=["goto:END", "llm_reply"])
        return Command(
            goto=END,
            update={"messages": [ai_message], "phase": current_phase},
        )

    except Exception as exc:  # noqa: BLE001
        logger.exception("chat_node failed")
        node_log(logger, "node.error", "chat_node",
                 config.get("configurable", {}).get("thread_id", "unknown"),
                 error=str(exc))
        error_msg = f"Sorry, I encountered an error: {exc}"
        # Do NOT call copilotkit_emit_message here — the LangGraph AG-UI bridge
        # handles error propagation automatically. Emitting a message AND returning
        # a phase=error Command causes two RUN_ERROR events in the same stream,
        # which the AG-UI event verifier rejects as "already errored".
        return Command(
            goto=END,
            update={"messages": [AIMessage(content=error_msg)], "phase": "error", "error": str(exc)},
        )
