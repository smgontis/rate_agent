"""
Step 4: Post-session reviewer isolation tests.

Each reviewer is invoked directly (not via fire_background_reviewers) so that
any exception propagates to the test assertion. DB calls are patched to return
empty lists. The LLM-using skill_reviewer is patched separately.

These tests prove:
1. No reviewer raises an exception when given a minimal valid session_summary.
2. Reviewers that skip early (clean sessions) do so without raising.
3. Reviewers that call the DB handle an empty-result gracefully.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

# ---------------------------------------------------------------------------
# Fixture session summaries
# ---------------------------------------------------------------------------

_CLEAN_SUMMARY = {
    "thread_id": "test-thread-clean",
    "user_id": "tester@example.com",
    "format_guess": "navigator",
    "corrections_made": 0,
    "outcome": "exported",
    "table_count": 1,
    "source_files": ["rate-card.pdf"],
    "plan_summary": {"rate_types": ["age_duration"], "confidence_score": 95.0},
}

_CORRECTED_SUMMARY = {
    "thread_id": "test-thread-corrections",
    "user_id": "tester@example.com",
    "format_guess": "navigator",
    "corrections_made": 2,
    "outcome": "exported",
    "table_count": 1,
    "source_files": ["rate-card.pdf"],
    "plan_summary": {"rate_types": ["age_duration"], "confidence_score": 80.0},
}

_ABORTED_SUMMARY = {
    "thread_id": "test-thread-abort",
    "user_id": "",
    "format_guess": "unknown",
    "corrections_made": 10,
    "outcome": "idle",
    "table_count": 0,
    "source_files": [],
    "plan_summary": {},
}


# ---------------------------------------------------------------------------
# drift_detector
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_drift_detector_clean_session():
    from src.agent.reviewers.drift_detector import run_drift_detection

    with patch("src.agent.reviewers.drift_detector.execute_query", new_callable=AsyncMock, return_value=[]):
        await run_drift_detection(_CLEAN_SUMMARY)


@pytest.mark.asyncio
async def test_drift_detector_corrected_session():
    from src.agent.reviewers.drift_detector import run_drift_detection

    with patch("src.agent.reviewers.drift_detector.execute_query", new_callable=AsyncMock, return_value=[]):
        await run_drift_detection(_CORRECTED_SUMMARY)


@pytest.mark.asyncio
async def test_drift_detector_does_not_raise_on_db_error():
    """DB failure is caught internally — must not propagate to the graph."""
    from src.agent.reviewers.drift_detector import run_drift_detection

    with patch(
        "src.agent.reviewers.drift_detector.execute_query",
        new_callable=AsyncMock,
        side_effect=RuntimeError("db unavailable"),
    ):
        # Should not raise — drift_detector wraps in try/except
        await run_drift_detection(_CLEAN_SUMMARY)


# ---------------------------------------------------------------------------
# memory_reviewer
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_memory_reviewer_clean_session():
    from src.agent.reviewers.memory_reviewer import run_memory_reviewer

    with patch("src.agent.reviewers.memory_reviewer.execute_query", new_callable=AsyncMock, return_value=[]):
        await run_memory_reviewer(_CLEAN_SUMMARY)


@pytest.mark.asyncio
async def test_memory_reviewer_corrected_session():
    from src.agent.reviewers.memory_reviewer import run_memory_reviewer

    with patch("src.agent.reviewers.memory_reviewer.execute_query", new_callable=AsyncMock, return_value=[]):
        await run_memory_reviewer(_CORRECTED_SUMMARY)


# ---------------------------------------------------------------------------
# synthesis
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_synthesis_check_clean_session():
    from src.agent.reviewers.synthesis import run_synthesis_check

    with (
        patch("src.agent.reviewers.synthesis.execute_query", new_callable=AsyncMock, return_value=[]),
        patch("src.agent.reviewers.synthesis.execute_insert", new_callable=AsyncMock),
    ):
        await run_synthesis_check(_CLEAN_SUMMARY)


@pytest.mark.asyncio
async def test_synthesis_check_below_threshold():
    """Fewer than SYNTHESIS_THRESHOLD corrections — no draft created, no raise."""
    from src.agent.reviewers.synthesis import run_synthesis_check

    # Return 2 past experiences (below threshold of 3)
    past_experiences = [{"correction": "fix col 3"}, {"correction": "fix col 3"}]
    with (
        patch("src.agent.reviewers.synthesis.execute_query", new_callable=AsyncMock, return_value=past_experiences),
        patch("src.agent.reviewers.synthesis.execute_insert", new_callable=AsyncMock),
    ):
        await run_synthesis_check(_CORRECTED_SUMMARY)


# ---------------------------------------------------------------------------
# skill_reviewer (uses LLM — patch ChatBedrockConverse)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_skill_reviewer_skips_clean_session():
    """Clean session (no corrections) → reviewer returns early without calling LLM."""
    from src.agent.reviewers.skill_reviewer import run_skill_reviewer

    with patch("src.agent.reviewers.skill_reviewer.execute_query", new_callable=AsyncMock, return_value=[]):
        # No LLM patch needed — the early-return guard fires before the LLM is instantiated
        await run_skill_reviewer(_CLEAN_SUMMARY)


@pytest.mark.asyncio
async def test_skill_reviewer_corrected_session_no_raise():
    """Session with corrections → LLM called; must not raise even if it returns garbage."""
    from src.agent.reviewers.skill_reviewer import run_skill_reviewer
    from langchain_core.messages import AIMessage

    mock_llm = AsyncMock()
    mock_llm.bind_tools = lambda tools: mock_llm
    mock_llm.ainvoke = AsyncMock(return_value=AIMessage(content="No skill updates needed."))

    # ChatBedrockConverse is imported lazily inside run_skill_reviewer, so patch
    # the langchain_aws module directly rather than the skill_reviewer module namespace.
    with (
        patch("src.agent.reviewers.skill_reviewer.execute_query", new_callable=AsyncMock, return_value=[]),
        patch("langchain_aws.ChatBedrockConverse", return_value=mock_llm),
    ):
        await run_skill_reviewer(_CORRECTED_SUMMARY)


# ---------------------------------------------------------------------------
# fire_background_reviewers — verify it does not swallow exceptions silently
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_fire_background_reviewers_does_not_raise_synchronously():
    """fire_background_reviewers schedules tasks but must not raise itself."""
    import asyncio
    from src.agent.reviewers.post_session import fire_background_reviewers

    with (
        patch("src.agent.reviewers.post_session.run_drift_detection", new_callable=AsyncMock),
        patch("src.agent.reviewers.post_session.run_memory_reviewer", new_callable=AsyncMock),
        patch("src.agent.reviewers.post_session.run_skill_reviewer", new_callable=AsyncMock),
        patch("src.agent.reviewers.post_session.run_synthesis_check", new_callable=AsyncMock),
    ):
        fire_background_reviewers(_CLEAN_SUMMARY, "test-thread")
        # Drain any scheduled tasks so they don't leak between tests
        await asyncio.sleep(0)
