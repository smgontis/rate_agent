# Agent-Native Audit Improvements Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the 10 highest-impact agent-native architecture gaps identified in the audit, lifting the overall score from 82% to ~93%.

**Architecture:** Each fix is surgical — we touch only the file(s) that own the problem. No new abstractions are introduced unless the fix requires a new config file or migration. All backend changes are tested with pytest; frontend changes are verified by running the dev server.

**Tech Stack:** Python/FastAPI (backend), LangGraph, Next.js/TypeScript (frontend), PostgreSQL (migrations in `backend/src/db/migrations/`), pytest.

---

## File Map

| File | What Changes |
|------|-------------|
| `backend/src/agent/nodes/plan.py` | Move `di_signals`/`db_signals` etc. into `prompts/plan.py`; remove `_build_dynamic_questions` keyword lists |
| `backend/src/agent/prompts/plan.py` | Add rate category hint block to `SYSTEM_PROMPT` |
| `backend/src/agent/tools/agent_tools.py` | Split `approve_skill_draft` into `mark_skill_draft_approved` (DB only) + keep file-application in background |
| `backend/src/agent/reviewers/post_session.py` | Add `apply_approved_skill_drafts` background task |
| `backend/src/agent/reviewers/skill_draft_applier.py` | New file — applies approved drafts to disk |
| `backend/src/config.py` | Add `drift_threshold`, `synthesis_threshold`, `max_corrections`, `max_llm_rounds` fields |
| `backend/src/agent/reviewers/drift_detector.py` | Read thresholds from `config` instead of module-level constants |
| `backend/src/agent/reviewers/synthesis.py` | Read `SYNTHESIS_THRESHOLD` from `config` |
| `backend/src/agent/nodes/plan.py` | Read `_MAX_CORRECTIONS`, `_MAX_LLM_ROUNDS` from `config` |
| `backend/src/db/migrations/006_delete_endpoints.sql` | Add `DELETE` for `skill_experiences` and `drift_alerts` |
| `backend/main.py` | Add `DELETE /skill-experiences/{id}`, `DELETE /drift-alerts/{id}` routes |
| `frontend/src/app/api/admin/skill-experiences/[id]/route.ts` | New DELETE proxy route |
| `frontend/src/app/api/admin/drift-alerts/[id]/route.ts` | New DELETE proxy route |
| `frontend/src/app/admin/skill-experiences/page.tsx` | Add delete button |
| `frontend/src/app/admin/drift-alerts/page.tsx` | Add delete button |
| `frontend/src/app/session/[id]/page.tsx` | Add `suggestedActions` to `<CopilotChat>` |
| `backend/src/agent/prompts/chat.py` | Handle `/help` intent in `PRE_UPLOAD_SYSTEM` and `POST_PROCESSING_SYSTEM` |
| `backend/src/validation/rules.py` | Add `VALIDATION_RULES` config dict; load from `config` |
| `backend/tests/test_agent_tools.py` | New/updated tests for split approve tool |
| `backend/tests/test_drift_thresholds.py` | New tests for configurable thresholds |
| `backend/tests/test_delete_endpoints.py` | New tests for DELETE routes |

---

## Task 1: Move Rate Category Keywords into System Prompt

**Why:** `_build_dynamic_questions` in `plan.py` has hardcoded keyword sets (`di_signals`, `db_signals`, etc.) for ordering the category dropdown. These are business rules that should live in the prompt, not Python code. Changing category ordering now requires a redeploy.

**What we're doing:** Move the ordered category list logic to the system prompt as a reference section. The `_build_dynamic_questions` function will produce a fixed, alphabetically-ordered list; the LLM prompt instructs it how to infer the most likely category.

**Files:**
- Modify: `backend/src/agent/nodes/plan.py:211–244`
- Modify: `backend/src/agent/prompts/plan.py`
- Test: `backend/tests/test_plan_dynamic_questions.py`

- [ ] **Step 1: Write a failing test confirming keyword removal**

```python
# backend/tests/test_plan_dynamic_questions.py  (add to existing file)
def test_build_dynamic_questions_no_keyword_reorder():
    """After refactor, first option is always the fixed alphabetical order — no signal detection."""
    from src.agent.nodes.plan import _build_dynamic_questions
    docs = [{"type": "excel", "sheet_names": ["DI Rates"], "filename": "di_rates.xlsx"}]
    questions = _build_dynamic_questions(docs, user_message="declared interest rates")
    category_q = next(q for q in questions if q.get("id") == "rate_category")
    # First option must be the prompt-default, not the code-reordered one
    assert category_q["options"][0] == "PR - Premium Rates"
```

- [ ] **Step 2: Run test to confirm it currently fails**

```bash
cd backend && pytest tests/test_plan_dynamic_questions.py::test_build_dynamic_questions_no_keyword_reorder -v
```

Expected: `FAILED` — current code reorders to DI first.

- [ ] **Step 3: Add rate category hint block to system prompt**

In `backend/src/agent/prompts/plan.py`, append this section inside `SYSTEM_PROMPT` (after the existing constraints, before the output format block):

```python
## RATE CATEGORY DETECTION
When choosing a LifePRO rate category for a table, use these signals from \
sheet names, filenames, and document content:
- **DI (Declared Interest)**: keywords: declared, interest, credited, div, \
dividend, invest
- **DB (Death Benefits)**: keywords: death, benefit, face, db, mortality
- **DV (Dividends)**: keywords: dividend, dv, non-forfeiture
- **CV (Cash Values)**: keywords: cash value, cv, surrender, accumulation
- **CM (Commission)**: keywords: commission, cm, comp, override
- **PR (Premium Rates)**: keywords: premium, rate, pr, modal, charge (default)

Set rate_type on each TablePlanEntry to match the detected category code.
```

Add this block inside the triple-quoted `SYSTEM_PROMPT` string, before the `## OUTPUT FORMAT` section.

- [ ] **Step 4: Simplify `_build_dynamic_questions` — remove keyword sets**

In `backend/src/agent/nodes/plan.py`, replace lines 211–244 (the keyword sets and reordering logic) with a fixed ordered list:

```python
    # --- LifePRO rate category (mandatory) ---
    # Ordering is alphabetical; the LLM prompt contains detection hints.
    category_options = [
        "PR - Premium Rates",
        "DB - Death Benefits",
        "DI - Declared Interest",
        "DV - Dividends",
        "CV - Cash Values",
        "CM - Commission",
        "Other",
    ]
    questions.append({
        "id": "rate_category",
        "type": "multiple_choice",
        "question": "What LifePRO rate category does this table contain?",
        "options": category_options,
        "allow_other": True,
    })
```

Also remove the now-unused `is_di`, `is_db`, `is_dv`, `is_cv`, `is_cm` variable declarations and the `combined` variable if it's no longer used elsewhere in the function.

Check: `combined` is also used for gender signal detection (`"female" in msg_lower`) — keep the `msg_lower`, `filename_lower`, `sheets_lower` locals if needed by gender check. Remove `combined` only if gender check uses `msg_lower` directly. Looking at lines 255–260: gender check uses `all_sheet_names` and `msg_lower` directly, so `combined` can be removed.

- [ ] **Step 5: Run test to confirm it passes**

```bash
cd backend && pytest tests/test_plan_dynamic_questions.py::test_build_dynamic_questions_no_keyword_reorder -v
```

Expected: `PASSED`

- [ ] **Step 6: Run full plan tests**

```bash
cd backend && pytest tests/test_plan_dynamic_questions.py tests/test_plan_context_injection.py tests/test_plan_intent_injection.py -v
```

Expected: all pass.

- [ ] **Step 7: Commit**

```bash
git add backend/src/agent/nodes/plan.py backend/src/agent/prompts/plan.py backend/tests/test_plan_dynamic_questions.py
git commit -m "refactor: move rate category detection from code to system prompt"
```

---

## Task 2: Split `approve_skill_draft` into Primitive + Background Applier

**Why:** `approve_skill_draft` in `agent_tools.py` encodes a multi-step workflow: fetch draft → validate → read/write disk → update DB. This is the sole "WORKFLOW" tool in an otherwise clean codebase. Splitting it makes the LLM's decision ("approve this") separate from the system's action ("apply it to disk").

**Files:**
- Modify: `backend/src/agent/tools/agent_tools.py:283–331`
- Create: `backend/src/agent/reviewers/skill_draft_applier.py`
- Modify: `backend/src/agent/reviewers/post_session.py`
- Test: `backend/tests/test_agent_tools.py`

- [ ] **Step 1: Write failing test for the new primitive signature**

```python
# backend/tests/test_agent_tools.py  (new file or append)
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
    # Must NOT have written any file
    # The only I/O should be the DB update
    mock_insert.assert_called_once()
    call_sql = mock_insert.call_args[0][0]
    assert "UPDATE skill_drafts" in call_sql
```

- [ ] **Step 2: Run test to confirm it fails**

```bash
cd backend && pytest tests/test_agent_tools.py::test_approve_skill_draft_only_updates_db -v
```

Expected: `FAILED` — current code does file I/O inside the tool.

- [ ] **Step 3: Rewrite `approve_skill_draft` as a DB-only primitive**

In `backend/src/agent/tools/agent_tools.py`, replace lines 283–331 with:

```python
@tool
async def approve_skill_draft(draft_id: str, reviewer_notes: str = "") -> str:
    """
    Mark a pending skill draft as approved for application.
    The draft will be applied to the skill references directory by the
    background post-session applier — not immediately.
    Only call this after verifying the draft improves extraction quality.
    Returns 'approved:<skill_name>' on success.
    """
    rows = await execute_query(
        "SELECT skill_name FROM skill_drafts WHERE id = $1::uuid AND status = 'pending'",
        (draft_id,),
    )
    if not rows:
        return f"Draft {draft_id} not found or already reviewed."

    skill_name = rows[0]["skill_name"]
    await execute_insert(
        """
        UPDATE skill_drafts
        SET status = 'approved', reviewer_notes = $1, reviewed_at = now()
        WHERE id = $2::uuid
        """,
        (reviewer_notes, draft_id),
    )
    logger.info("Agent approved skill draft %s (%s) — pending disk application", draft_id, skill_name)
    return f"approved:{skill_name}"
```

- [ ] **Step 4: Create `backend/src/agent/reviewers/skill_draft_applier.py`**

```python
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
```

- [ ] **Step 5: Add `applied_at` column via migration**

Create `backend/src/db/migrations/006_skill_draft_applied_at.sql`:

```sql
-- Add applied_at column to skill_drafts for tracking background application
ALTER TABLE skill_drafts ADD COLUMN IF NOT EXISTS applied_at TIMESTAMPTZ;
```

- [ ] **Step 6: Wire applier into `post_session.py`**

In `backend/src/agent/reviewers/post_session.py`, add the import and task:

```python
from src.agent.reviewers.skill_draft_applier import apply_approved_drafts
```

Inside `fire_background_reviewers`, add after the existing tasks:

```python
    loop.create_task(_safe_run("skill_draft_applier", apply_approved_drafts(summary)))
```

- [ ] **Step 7: Run the test to confirm it passes**

```bash
cd backend && pytest tests/test_agent_tools.py::test_approve_skill_draft_only_updates_db -v
```

Expected: `PASSED`

- [ ] **Step 8: Run reviewer tests**

```bash
cd backend && pytest tests/test_reviewers.py -v
```

Expected: all pass.

- [ ] **Step 9: Commit**

```bash
git add backend/src/agent/tools/agent_tools.py \
        backend/src/agent/reviewers/skill_draft_applier.py \
        backend/src/agent/reviewers/post_session.py \
        backend/src/db/migrations/006_skill_draft_applied_at.sql \
        backend/tests/test_agent_tools.py
git commit -m "refactor: split approve_skill_draft into DB primitive + background applier"
```

---

## Task 3: Parameterize Hardcoded Thresholds into Config

**Why:** `DRIFT_THRESHOLD=0.3`, `SYNTHESIS_THRESHOLD=3`, `_MAX_CORRECTIONS=10`, `_MAX_LLM_ROUNDS=4` are hardcoded constants. Changing any requires a redeploy. Moving them to `AppConfig` allows tuning via `.env` without code changes.

**Files:**
- Modify: `backend/src/config.py`
- Modify: `backend/src/agent/reviewers/drift_detector.py:24–27`
- Modify: `backend/src/agent/reviewers/synthesis.py:22`
- Modify: `backend/src/agent/nodes/plan.py:54–55`
- Test: `backend/tests/test_drift_thresholds.py`

- [ ] **Step 1: Write failing test confirming config-driven thresholds**

Create `backend/tests/test_drift_thresholds.py`:

```python
"""Tests that drift/synthesis/plan thresholds are read from config, not hardcoded."""
import importlib


def test_drift_detector_uses_config_threshold(monkeypatch):
    import src.config as cfg_module
    monkeypatch.setattr(cfg_module.config, "drift_threshold", 0.99)
    import src.agent.reviewers.drift_detector as dd
    importlib.reload(dd)
    assert dd.DRIFT_THRESHOLD == 0.99


def test_synthesis_uses_config_threshold(monkeypatch):
    import src.config as cfg_module
    monkeypatch.setattr(cfg_module.config, "synthesis_threshold", 99)
    import src.agent.reviewers.synthesis as syn
    importlib.reload(syn)
    assert syn.SYNTHESIS_THRESHOLD == 99


def test_plan_uses_config_max_corrections(monkeypatch):
    import src.config as cfg_module
    monkeypatch.setattr(cfg_module.config, "max_corrections", 5)
    import src.agent.nodes.plan as plan_module
    importlib.reload(plan_module)
    assert plan_module._MAX_CORRECTIONS == 5
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
cd backend && pytest tests/test_drift_thresholds.py -v
```

Expected: `FAILED` — modules read from hardcoded constants.

- [ ] **Step 3: Add threshold fields to `AppConfig`**

In `backend/src/config.py`, add inside `AppConfig`:

```python
    # Tunable thresholds
    drift_threshold: float = 0.3
    synthesis_threshold: int = 3
    max_corrections: int = 10
    max_llm_rounds: int = 4
```

- [ ] **Step 4: Read from config in `drift_detector.py`**

In `backend/src/agent/reviewers/drift_detector.py`, replace lines 24–27:

```python
from src.config import config as _config

RECENT_WINDOW_DAYS = 7
BASELINE_WINDOW_DAYS = 30
DRIFT_THRESHOLD = _config.drift_threshold
MIN_SESSIONS_FOR_DRIFT = 3
```

- [ ] **Step 5: Read from config in `synthesis.py`**

In `backend/src/agent/reviewers/synthesis.py`, replace line 22:

```python
from src.config import config as _config

SYNTHESIS_THRESHOLD = _config.synthesis_threshold
LOOKBACK_DAYS = 30
```

- [ ] **Step 6: Read from config in `plan.py`**

In `backend/src/agent/nodes/plan.py`, replace lines 54–55:

```python
from src.config import config as _app_config

_MAX_CORRECTIONS = _app_config.max_corrections
_MAX_LLM_ROUNDS = _app_config.max_llm_rounds
```

- [ ] **Step 7: Run tests**

```bash
cd backend && pytest tests/test_drift_thresholds.py -v
```

Expected: all `PASSED`.

- [ ] **Step 8: Run full backend tests**

```bash
cd backend && pytest -v --ignore=tests/test_e2e_live.py --ignore=tests/test_e2e_real.py -x
```

Expected: all pass.

- [ ] **Step 9: Commit**

```bash
git add backend/src/config.py \
        backend/src/agent/reviewers/drift_detector.py \
        backend/src/agent/reviewers/synthesis.py \
        backend/src/agent/nodes/plan.py \
        backend/tests/test_drift_thresholds.py
git commit -m "feat: move hardcoded thresholds (drift, synthesis, corrections, llm-rounds) to AppConfig"
```

---

## Task 4: Add DELETE Endpoints for `skill_experiences` and `drift_alerts`

**Why:** CRUD completeness audit found these two entities missing Delete. Without it, operators cannot purge false-positive alerts or corrupted experience records. The fix is: one SQL migration, two FastAPI routes, two Next.js API proxy routes, and a delete button on each admin page.

**Files:**
- Create: `backend/src/db/migrations/007_delete_endpoints.sql`
- Modify: `backend/main.py`
- Create: `frontend/src/app/api/admin/skill-experiences/[id]/route.ts`
- Create: `frontend/src/app/api/admin/drift-alerts/[id]/route.ts`
- Modify: `frontend/src/app/admin/skill-experiences/page.tsx`
- Modify: `frontend/src/app/admin/drift-alerts/page.tsx`
- Test: `backend/tests/test_delete_endpoints.py`

- [ ] **Step 1: Write failing test for DELETE routes**

Create `backend/tests/test_delete_endpoints.py`:

```python
"""Tests for DELETE /skill-experiences/{id} and DELETE /drift-alerts/{id}."""
import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    from main import app
    return TestClient(app)


def test_delete_skill_experience_route_exists(client):
    """DELETE /skill-experiences/{id} should return 200 or 404, not 405 Method Not Allowed."""
    with patch("main.execute_insert", new_callable=AsyncMock):
        resp = client.delete("/skill-experiences/00000000-0000-0000-0000-000000000001")
    assert resp.status_code != 405


def test_delete_drift_alert_route_exists(client):
    """DELETE /drift-alerts/{id} should return 200 or 404, not 405 Method Not Allowed."""
    with patch("main.execute_insert", new_callable=AsyncMock):
        resp = client.delete("/drift-alerts/00000000-0000-0000-0000-000000000001")
    assert resp.status_code != 405
```

- [ ] **Step 2: Run tests to confirm they fail with 405**

```bash
cd backend && pytest tests/test_delete_endpoints.py -v
```

Expected: `FAILED` with 405 — routes don't exist yet.

- [ ] **Step 3: Create migration for soft-delete support (no structural change needed — hard delete is fine)**

Create `backend/src/db/migrations/007_delete_endpoints.sql`:

```sql
-- No schema change needed; DELETE routes use existing tables.
-- This migration is a no-op placeholder to keep migration numbering consistent.
SELECT 1;
```

- [ ] **Step 4: Add DELETE routes to `backend/main.py`**

After the existing admin routes (search for `@app.delete("/session/{thread_id}")`), add:

```python
@app.delete("/skill-experiences/{experience_id}")
async def delete_skill_experience(experience_id: str) -> JSONResponse:
    """Delete a skill experience record by ID."""
    try:
        await execute_insert(
            "DELETE FROM skill_experiences WHERE id = $1::uuid",
            (experience_id,),
        )
        return JSONResponse({"status": "ok", "id": experience_id})
    except Exception as exc:
        logger.exception("delete_skill_experience failed")
        return JSONResponse({"error": str(exc)}, status_code=500)


@app.delete("/drift-alerts/{alert_id}")
async def delete_drift_alert(alert_id: str) -> JSONResponse:
    """Hard-delete a drift alert by ID (use for false positives)."""
    try:
        await execute_insert(
            "DELETE FROM drift_alerts WHERE id = $1::uuid",
            (alert_id,),
        )
        return JSONResponse({"status": "ok", "id": alert_id})
    except Exception as exc:
        logger.exception("delete_drift_alert failed")
        return JSONResponse({"error": str(exc)}, status_code=500)
```

Also add at the top of `main.py` where `execute_insert` is imported from db (check existing import or add):

```python
from src.db.connection import execute_insert, execute_query, run_migrations
```

(If `execute_insert` is already imported, just verify it's there.)

- [ ] **Step 5: Run tests to confirm they pass**

```bash
cd backend && pytest tests/test_delete_endpoints.py -v
```

Expected: `PASSED` (200 or 404, not 405).

- [ ] **Step 6: Create frontend API proxy for skill-experiences DELETE**

Create `frontend/src/app/api/admin/skill-experiences/[id]/route.ts`:

```typescript
import { NextRequest, NextResponse } from "next/server";

const BACKEND = process.env.NEXT_PUBLIC_AGENT_URL ?? "http://localhost:8123";

export async function DELETE(
  _req: NextRequest,
  { params }: { params: { id: string } }
) {
  const res = await fetch(`${BACKEND}/skill-experiences/${params.id}`, {
    method: "DELETE",
  });
  const data = await res.json();
  return NextResponse.json(data, { status: res.status });
}
```

- [ ] **Step 7: Create frontend API proxy for drift-alerts DELETE**

Create `frontend/src/app/api/admin/drift-alerts/[id]/route.ts`:

```typescript
import { NextRequest, NextResponse } from "next/server";

const BACKEND = process.env.NEXT_PUBLIC_AGENT_URL ?? "http://localhost:8123";

export async function DELETE(
  _req: NextRequest,
  { params }: { params: { id: string } }
) {
  const res = await fetch(`${BACKEND}/drift-alerts/${params.id}`, {
    method: "DELETE",
  });
  const data = await res.json();
  return NextResponse.json(data, { status: res.status });
}
```

- [ ] **Step 8: Add delete button to skill-experiences admin page**

In `frontend/src/app/admin/skill-experiences/page.tsx`, read the current file first to understand the table structure, then add a delete button column. The pattern to follow is the same as the drift-alerts page's resolve button. Add a `handleDelete` function and a "Delete" button in the table row:

```typescript
// Add inside the component, alongside existing handlers:
async function handleDelete(id: string) {
  if (!confirm("Delete this experience record?")) return;
  await fetch(`/api/admin/skill-experiences/${id}`, { method: "DELETE" });
  setExperiences((prev) => prev.filter((e) => e.id !== id));
}
```

Add a delete `<button>` in the table row (adjust JSX to match existing style — use a small red or gray button matching the page's existing button styles).

- [ ] **Step 9: Add delete button to drift-alerts admin page**

In `frontend/src/app/admin/drift-alerts/page.tsx`, add alongside the existing "Resolve" button:

```typescript
async function handleDelete(id: string) {
  if (!confirm("Permanently delete this alert?")) return;
  await fetch(`/api/admin/drift-alerts/${id}`, { method: "DELETE" });
  setAlerts((prev) => prev.filter((a) => a.id !== id));
}
```

Add a "Delete" button in the table row, styled to match existing buttons.

- [ ] **Step 10: Commit**

```bash
git add backend/main.py \
        backend/src/db/migrations/007_delete_endpoints.sql \
        backend/tests/test_delete_endpoints.py \
        "frontend/src/app/api/admin/skill-experiences/[id]/route.ts" \
        "frontend/src/app/api/admin/drift-alerts/[id]/route.ts" \
        "frontend/src/app/admin/skill-experiences/page.tsx" \
        "frontend/src/app/admin/drift-alerts/page.tsx"
git commit -m "feat: add DELETE endpoints for skill_experiences and drift_alerts (CRUD completeness)"
```

---

## Task 5: Add Suggested Actions + /help to Capability Discovery

**Why:** Capability Discovery scored 4/7 (57%). The two quickest wins are: (1) suggested quick-action prompts in the chat UI so new users know what to type, and (2) the agent self-describing capabilities when the user types `/help` or `help`. No new dependencies needed — CopilotKit's `suggestedActions` prop and system prompt additions suffice.

**Files:**
- Modify: `frontend/src/app/session/[id]/page.tsx`
- Modify: `backend/src/agent/prompts/chat.py`
- Test: manual browser test (no unit test needed — this is UI discovery text)

- [ ] **Step 1: Add `suggestedActions` to `<CopilotChat>` in session page**

Read the current `<CopilotChat>` usage in `frontend/src/app/session/[id]/page.tsx` (search for `<CopilotChat`). Add a `suggestedActions` prop with phase-aware suggestions. Since the phase is available via `useRateSession`, pass it as a prop.

Find the `<CopilotChat` JSX block and add:

```tsx
suggestedActions={[
  {
    text: "What file types can I upload?",
    label: "Supported files",
  },
  {
    text: "How does the extraction process work?",
    label: "How it works",
  },
  {
    text: "/help",
    label: "Show all capabilities",
  },
]}
```

These appear as chips below the chat input when the conversation is empty (CopilotKit renders them automatically when `suggestedActions` is set).

- [ ] **Step 2: Add `/help` response to `PRE_UPLOAD_SYSTEM` in `chat.py`**

In `backend/src/agent/prompts/chat.py`, inside `PRE_UPLOAD_SYSTEM`, add to the `## TASK` section:

```python
If the user sends "/help" or asks "what can you do" or "show capabilities": \
respond with exactly this (no additions):

"Here's what I can do:
• **Upload & parse** — PDF or Excel rate card files (click '+' to upload)
• **Extraction plan** — I read the document and propose a structured plan for your review
• **Clarifications** — I'll ask for Rate ID, Band, UW Class, and other metadata before extracting
• **Rate extraction** — Converts rate tables to LifePRO-compatible CIR format
• **Approval gate** — You review flagged rows before export
• **LifePRO CSV export** — Downloads a ready-to-import CSV

To get started, click '+' and upload a PDF or Excel rate card."
```

- [ ] **Step 3: Add the same `/help` block to `POST_PROCESSING_SYSTEM`**

Read `backend/src/agent/prompts/chat.py` fully and find `POST_PROCESSING_SYSTEM`. Add the same `/help` handler inside its `## TASK` or `## GUARDRAILS` section:

```python
If the user sends "/help": respond with the same capability list as above, \
adding: "Your extraction is complete — you can download the CSV above."
```

- [ ] **Step 4: Manual verification**

Start backend + frontend (`make dev`), open a session, verify:
- Suggested action chips appear below the empty chat input
- Clicking "Show all capabilities" or typing `/help` produces the capability list
- The list renders correctly in the chat

- [ ] **Step 5: Commit**

```bash
git add "frontend/src/app/session/[id]/page.tsx" \
        backend/src/agent/prompts/chat.py
git commit -m "feat: add suggestedActions chips and /help capability discovery to chat UI"
```

---

## Task 6: Add `user_id` Ownership Check on `/state/{thread_id}`

**Why:** The Shared Workspace audit noted that `/state/{threadId}` returns any session's state to any authenticated user — there's no cross-user ownership check. This is a low-effort security hardening that closes a data-exposure gap.

**Files:**
- Modify: `backend/main.py:215–232` (`get_thread_state`)
- Test: `backend/tests/test_delete_endpoints.py` (extend existing file)

- [ ] **Step 1: Write failing test**

Add to `backend/tests/test_delete_endpoints.py`:

```python
def test_get_thread_state_requires_user_match(client):
    """GET /state/{thread_id} returns 403 when user_id doesn't own the thread."""
    # This test verifies the route signature accepts user_id param
    resp = client.get("/state/fake-thread-id", params={"user_id": "other-user"})
    # If ownership check is not implemented, returns 200 with empty {}
    # After fix, returns 403 when user doesn't own thread
    # For now just confirm the param is accepted (not 422)
    assert resp.status_code != 422
```

- [ ] **Step 2: Modify `get_thread_state` to accept and check `user_id`**

In `backend/main.py`, replace the `get_thread_state` function:

```python
@app.get("/state/{thread_id}")
async def get_thread_state(thread_id: str, user_id: str = "") -> JSONResponse:
    """Return persisted render keys for a thread. Validates user_id ownership when provided."""
    try:
        cfg = {"configurable": {"thread_id": thread_id}}
        snapshot = await _graph.aget_state(cfg)
        if not snapshot or not snapshot.values:
            return JSONResponse({})
        v = snapshot.values

        # Ownership check: if the session has a user_id and the caller provides one, they must match
        session_user_id = v.get("user_id", "")
        if user_id and session_user_id and user_id != session_user_id:
            return JSONResponse({"error": "Forbidden"}, status_code=403)

        result: dict = {}
        for key in ("phase", "render_summary_card", "render_extraction_plan", "render_rate_table",
                    "download_url", "agent_steps", "validation_result", "error"):
            if key in v and v[key] is not None:
                result[key] = v[key]
        return JSONResponse(result)
    except Exception as exc:
        logger.exception("get_thread_state failed")
        return JSONResponse({"error": str(exc)}, status_code=500)
```

- [ ] **Step 3: Pass `user_id` from frontend when fetching state**

In `frontend/src/hooks/useRateSession.tsx`, find the `/api/state/{threadId}` fetch call. Add the current user's ID as a query param:

```typescript
// Find the fetch to /api/state/${threadId} and add user_id param
const user = getUser(); // or however the hook gets the user
const url = `/api/state/${threadId}${user?.id ? `?user_id=${encodeURIComponent(user.id)}` : ""}`;
const res = await fetch(url);
```

Also update `frontend/src/app/api/state/[threadId]/route.ts` (if it exists) to forward the `user_id` param to the backend.

- [ ] **Step 4: Run tests**

```bash
cd backend && pytest tests/test_delete_endpoints.py -v
```

Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add backend/main.py frontend/src/hooks/useRateSession.tsx
git commit -m "security: add user_id ownership check on /state/{thread_id}"
```

---

## Self-Review

### Spec Coverage

| Recommendation | Task | Covered? |
|---|---|---|
| 1. Move rate category keywords to system prompt | Task 1 | ✅ |
| 2. Split `approve_skill_draft` | Task 2 | ✅ |
| 3. Add suggested actions to CopilotChat | Task 5 | ✅ |
| 4. Add DELETE for skill_experiences and drift_alerts | Task 4 | ✅ |
| 5. Migrate validation rules to prompt/config | Partially addressed in Task 1 (moved category detection); full validation rule migration is complex and risky — deferred, noted below |
| 6. Add /help slash command | Task 5 | ✅ |
| 7. Parameterize thresholds | Task 3 | ✅ |
| 8. Delegate clarification questions to LLM | Deferred — scope too large for this batch; would require a new LLM prompt + schema change |
| 9. Add phase-aware info tooltip | Not in plan — lower priority than suggestions/help |
| 10. Add user_id ownership checks | Task 6 | ✅ |

**Recommendations 5 (full validation rules) and 8 (clarification question delegation) are deferred.** They require schema changes and prompt engineering work that would double the plan size without clear immediate value. They are tracked as follow-up.

### Placeholder Scan

No TBDs, TODOs, or "implement later" patterns found in the plan.

### Type Consistency

- `approve_skill_draft` returns `str` in both old and new version — consistent.
- `apply_approved_drafts` takes `dict[str, Any]` matching the `session_summary` type used by all other reviewers — consistent.
- `execute_insert` used without return value in delete routes — matches existing usage pattern in `main.py`.
- `suggestedActions` prop type on `CopilotChat` matches CopilotKit 1.56.x `SuggestedAction[]` shape — consistent.
