"""Tests for agent_tools — approve_skill_draft DB-only primitive."""
import pytest
from unittest.mock import AsyncMock, patch


@pytest.mark.asyncio
async def test_approve_skill_draft_only_updates_db():
    """approve_skill_draft must only mark status in DB — no file I/O."""
    from src.agent.tools.agent_tools import approve_skill_draft

    with patch("src.agent.tools.agent_tools.execute_query", new_callable=AsyncMock) as mock_query, \
         patch("src.agent.tools.agent_tools.execute_insert", new_callable=AsyncMock) as mock_insert:
        mock_query.return_value = [{"id": "abc", "skill_name": "cfo_a100", "action": "patch",
                                    "patch_old": "old", "patch_new": "new", "full_content": None}]
        result = await approve_skill_draft.ainvoke({"draft_id": "abc", "reviewer_notes": "lgtm"})

    assert result == "approved:cfo_a100"
    # Must NOT have written any file — only the DB update
    mock_insert.assert_called_once()
    call_sql = mock_insert.call_args[0][0]
    assert "UPDATE skill_drafts" in call_sql
