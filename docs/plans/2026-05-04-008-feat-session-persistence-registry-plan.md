---
title: "feat: Add backend session registry so sessions survive browser restart"
type: feat
status: active
date: 2026-05-04
origin: docs/brainstorms/2026-05-04-session-persistence-requirements.md
---

# feat: Add Backend Session Registry for Session Persistence

## Overview

Sessions are currently indexed only in browser localStorage. When the browser restarts or localStorage is cleared, users lose their entire session list — even though all session data lives safely in Aurora PostgreSQL via LangGraph checkpoints. This plan adds a `sessions` table, two new FastAPI endpoints, a Next.js proxy route, and a dual-write from the frontend so that sessions survive browser restarts.

## Problem Frame

`frontend/src/lib/sessions.ts` is the sole source of truth for the session list. It reads/writes `localStorage["rea_sessions"]`. On browser restart this is gone. The backend already stores every session's full state in PostgreSQL (`checkpoints` / `checkpoint_writes` / `checkpoint_blobs` tables), but there is no endpoint to list sessions by user. This plan adds a thin `sessions` metadata table that the frontend dual-writes to, and reads from on dashboard load. (See origin: `docs/brainstorms/2026-05-04-session-persistence-requirements.md`)

## Requirements Trace

- R1. PostgreSQL native-Windows setup documented in `CLAUDE.md`
- R2. App falls back to localStorage-only when `DATABASE_URL` is absent — no regression
- R3. `sessions` table in migration `003_sessions.sql` with `UNIQUE(thread_id)` and `(user_id, created_at DESC)` index
- R4. `POST /sessions` upserts a session row
- R5. `GET /sessions?user_id={id}` returns all rows for the user, `created_at DESC`; returns `{"sessions": [], "source": "memory"}` when `DATABASE_URL` absent
- R6. `DELETE /session/{thread_id}` extended to also delete from `sessions`
- R7. `saveSession()` calls `POST /api/sessions` only when `phase`, `file_names`, or `s3_keys` change
- R8. `updateSession()` calls `POST /api/sessions` only when patching `phase`, `file_names`, or `s3_keys`
- R9. New proxy route `frontend/src/app/api/sessions/route.ts` forwards `GET`/`POST` to backend
- R10. Dashboard load calls `GET /api/sessions`, merges result with localStorage (server wins on conflict)
- R11. Backend unavailable → silent localStorage-only fallback; `source: "memory"` response → no indicator; runtime DB error → non-blocking console warning (internal-only deployment, accepted risk)
- R12. Re-login with same email after browser restart → all sessions visible in dashboard

## Scope Boundaries

- **Out of scope:** Real auth / JWT tokens — `btoa(email)` user ID unchanged
- **Out of scope:** Session sharing across users or public URLs
- **Out of scope:** Backfilling historical sessions created before this migration — they appear after next open+save
- **Phase writeback:** `phase` in `sessions` table is frontend-written only; recovered sessions may show stale phase if browser closed mid-agent-turn — accepted limitation

### Accepted Security Risk

`GET /sessions?user_id=` and `POST /sessions` are unauthenticated. `btoa(email)` is trivially reversible. This is an accepted risk for this internal-network-only deployment. If deployment scope expands, these endpoints require a server-side ownership check before shipping. (See `docs/brainstorms/2026-05-04-session-persistence-requirements.md` — Deferred / Open Questions)

## Context & Research

### Relevant Code and Patterns

- `backend/src/db/connection.py` — `execute_query(query, params)` / `execute_insert(query, params)`: asyncpg `$1`/`$2` positional params; auto-degrades when `DATABASE_URL` absent. Use these helpers for all new endpoints.
- `backend/src/db/migrations/001_self_evolving.sql` — `TEXT[]` for string lists (`trigger_patterns`, `preferred_formats`); `JSONB` for structured dicts. `file_names` and `s3_keys` → `TEXT[]`.
- `backend/src/db/migrations/002_phase3_user_drift.sql` — `preferred_formats TEXT[] DEFAULT '{}'` is the direct precedent for array columns with defaults.
- `backend/main.py` lines 201–219 — `DELETE /session/{thread_id}` opens its own `asyncpg.connect()` block (three-table delete, no helper). Extend by adding a fourth `DELETE FROM sessions WHERE thread_id = $1` inside the same block.
- `frontend/src/app/api/session/[threadId]/route.ts` — canonical proxy shape: `AGENT_URL = process.env.AGENT_URL || "http://localhost:8123"`, `await params`, `encodeURIComponent` on path segments, `NextResponse.json(body, { status: res.status })`.
- `frontend/src/app/api/admin/skill-experiences/route.ts` — shows how to forward query params: `url.searchParams.set("key", value)` before passing `url.toString()` to `fetch`.
- `frontend/src/app/dashboard/page.tsx` lines 54–59 — sessions loaded via synchronous `getSessions()` in `useEffect`; needs async backend fetch added.
- `frontend/src/lib/sessions.ts` — `saveSession(session: RateSession)`, `updateSession(id, patch: Partial<RateSession>)`, `createSession(...)` already calls `saveSession` internally.
- `frontend/src/components/NewSessionModal.tsx` line 43 — calls `createSession(...)` then immediately `updateSession(session.id, { phase: "ready", s3Keys, fileNames })`.

### Institutional Learnings

- Every migration DDL statement must use `IF NOT EXISTS` — `run_migrations()` runs on every startup with no migration state table.
- `execute_query` returns `[]` and `execute_insert` no-ops silently when `DATABASE_URL` is absent — free graceful degradation.
- Query params are NOT auto-forwarded by Next.js proxy routes; must use `url.searchParams.set(...)` explicitly.
- `btoa(email)` produces URL-unsafe base64 (`+`, `/`, `=`); must use `encodeURIComponent(userId)` at every URL construction site.

## Key Technical Decisions

- **`TEXT[]` for `file_names` and `s3_keys`:** Matches existing `preferred_formats TEXT[]` precedent. asyncpg serializes Python lists to `TEXT[]` natively. No need for `JSONB`.
- **`source` field in `GET /sessions` response:** `{"sessions": [...], "source": "database"}` vs `{"sessions": [], "source": "memory"}` lets the dashboard distinguish "no sessions in DB" from "DB not configured" without checking `DATABASE_URL` on the frontend.
- **Server-wins merge on conflict:** When the same `thread_id` exists in both localStorage and the DB response, the DB row overwrites localStorage for `phase`, `file_names`, `s3_keys`. The `name` and `agentType` fields from localStorage are preserved if absent from the DB row.
- **Upsert trigger scoped to recovery fields:** Only `phase`, `file_names`, `s3_keys` changes trigger `POST /api/sessions`. Other patches (e.g., `downloadUrl`, `error`) write to localStorage only, avoiding write amplification during streaming.
- **`encodeURIComponent` at URL construction:** Required at all frontend call sites building `?user_id=` query strings. The `URL` + `searchParams` API handles encoding automatically; direct string interpolation does not.
- **R11 split:** `source: "memory"` response → silent localStorage-only mode (no toast). Fetch error / 5xx → `console.warn` only for this internal deployment. This is the accepted-risk position documented above.

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for review, not implementation specification.*

```
Browser restart → user re-logs in → dashboard useEffect fires
  ├── getSessions() → localStorage (fast path, may be empty)
  ├── fetch GET /api/sessions?user_id=<encoded>
  │     └── proxy → GET /sessions?user_id=<encoded>  (FastAPI)
  │           ├── DATABASE_URL absent → {sessions:[], source:"memory"}
  │           └── DATABASE_URL set → SELECT * FROM sessions WHERE user_id=$1
  │                                   → {sessions:[...], source:"database"}
  └── merge(localSessions, serverSessions)
        → server wins on phase/file_names/s3_keys for same thread_id
        → localStorage-only entries preserved
        → setSessions(merged) + saveAll to localStorage

Session create/update (dual-write)
  saveSession(session) or updateSession(id, {phase|fileNames|s3Keys})
    ├── localStorage write (unchanged)
    └── if changed fields ∩ {phase, file_names, s3_keys} not empty:
          POST /api/sessions → proxy → POST /sessions (FastAPI)
                                        → INSERT INTO sessions ON CONFLICT(thread_id)
                                           DO UPDATE SET ...
```

## Implementation Units

- [ ] **Unit 1: PostgreSQL migration — `sessions` table**

**Goal:** Add the `sessions` table with required indexes and idempotent DDL.

**Requirements:** R3

**Dependencies:** None

**Files:**
- Create: `backend/src/db/migrations/003_sessions.sql`

**Approach:**
- `CREATE TABLE IF NOT EXISTS sessions` with columns: `thread_id TEXT PRIMARY KEY`, `user_id TEXT NOT NULL`, `name TEXT NOT NULL`, `user_name TEXT NOT NULL`, `agent_type TEXT NOT NULL`, `phase TEXT NOT NULL DEFAULT 'idle'`, `file_names TEXT[] NOT NULL DEFAULT '{}'`, `s3_keys TEXT[] NOT NULL DEFAULT '{}'`, `created_at TIMESTAMPTZ DEFAULT now()`, `updated_at TIMESTAMPTZ DEFAULT now()`
- `CREATE UNIQUE INDEX IF NOT EXISTS idx_sessions_thread_id ON sessions(thread_id)` — required for `ON CONFLICT(thread_id)` upsert
- `CREATE INDEX IF NOT EXISTS idx_sessions_user_created ON sessions(user_id, created_at DESC)` — required for efficient `GET /sessions?user_id=`
- Every DDL statement uses `IF NOT EXISTS` — migration runs on every backend startup

**Patterns to follow:**
- `backend/src/db/migrations/001_self_evolving.sql` — `IF NOT EXISTS` on every statement
- `backend/src/db/migrations/002_phase3_user_drift.sql` — `TEXT[] DEFAULT '{}'` array column pattern

**Test scenarios:**
- Test expectation: none — pure DDL migration; verified by Unit 2 endpoint tests and Unit 7 integration smoke test

**Verification:**
- Backend starts without error when `DATABASE_URL` is set and `003_sessions.sql` is in the migrations directory
- `\d sessions` in psql shows all columns, the unique index on `thread_id`, and the composite index on `(user_id, created_at DESC)`
- Running backend startup twice (migration idempotency) does not produce errors

---

- [ ] **Unit 2: Backend `POST /sessions` and `GET /sessions` endpoints**

**Goal:** Add the two new session registry endpoints to `backend/main.py`.

**Requirements:** R4, R5, R11

**Dependencies:** Unit 1

**Files:**
- Modify: `backend/main.py`

**Approach:**
- `POST /sessions`: accepts a JSON body with all `sessions` table fields. Uses `execute_insert` with an `INSERT INTO sessions (...) VALUES (...) ON CONFLICT(thread_id) DO UPDATE SET name=$2, user_name=$3, agent_type=$4, phase=$5, file_names=$6, s3_keys=$7, updated_at=now()`. Returns `{"status": "ok"}`.
- When `DATABASE_URL` is absent, `execute_insert` already no-ops — endpoint returns `{"status": "ok", "persisted": false}` to let the frontend detect degraded mode.
- `GET /sessions`: reads `user_id` query param (FastAPI auto-decodes URL-encoded value). Uses `execute_query` with `SELECT thread_id, user_id, name, user_name, agent_type, phase, file_names, s3_keys, created_at, updated_at FROM sessions WHERE user_id=$1 ORDER BY created_at DESC`. Returns `{"sessions": [...], "source": "database"}`.
- When `DATABASE_URL` is absent, `execute_query` returns `[]` — endpoint returns `{"sessions": [], "source": "memory"}`.
- asyncpg returns `TEXT[]` columns as Python lists automatically — no manual JSON parsing needed.

**Patterns to follow:**
- `backend/src/db/connection.py` `execute_query` / `execute_insert` helpers
- Existing admin endpoints in `backend/main.py` (e.g., `GET /skill-experiences`) for the response shape

**Test scenarios:**
- Happy path POST: valid session body → row upserted, `{"status": "ok"}` returned
- Happy path GET: existing rows for `user_id` → returned sorted by `created_at DESC`
- POST upsert: same `thread_id` with updated `phase` → row updated, not duplicated
- GET empty: no rows for `user_id` → `{"sessions": [], "source": "database"}`
- GET/POST with `DATABASE_URL` absent → returns graceful response with `source: "memory"` / `persisted: false`, no 500
- GET URL-encoded `user_id`: `btoa("user@example.com")` contains `+`, `/`, `=` — FastAPI auto-decodes, correct rows returned

**Verification:**
- `curl -X POST http://localhost:8123/sessions -H "Content-Type: application/json" -d '{...}'` returns `{"status": "ok"}`
- `curl "http://localhost:8123/sessions?user_id=<encoded>"` returns the upserted row

---

- [ ] **Unit 3: Extend `DELETE /session/{thread_id}` to remove from `sessions` table**

**Goal:** When a session is deleted, its row is removed from both the LangGraph checkpoint tables and the new `sessions` table.

**Requirements:** R6

**Dependencies:** Unit 1

**Files:**
- Modify: `backend/main.py` (lines 201–219, `delete_session` handler)

**Approach:**
- Inside the existing raw `asyncpg.connect()` block in `delete_session`, add a fourth delete statement: `await conn.execute("DELETE FROM sessions WHERE thread_id = $1", thread_id)` — placed after the three existing LangGraph table deletes.
- The existing `if not database_url: return JSONResponse(...)` guard already handles the `DATABASE_URL`-absent case — no change needed there.
- Do not refactor to use `execute_insert` — the existing handler uses a single connection for all four deletes intentionally.

**Patterns to follow:**
- Existing `delete_session` handler in `backend/main.py` — extend in place, same pattern

**Test scenarios:**
- Delete existing session: row removed from `sessions` table AND from `checkpoints`/`checkpoint_writes`/`checkpoint_blobs`
- Delete non-existent `thread_id`: handler completes without error (no row in `sessions` — `DELETE` with no match is a no-op in PostgreSQL)
- Delete with `DATABASE_URL` absent: existing early-return guard fires, no DB call attempted

**Verification:**
- After `DELETE /session/{id}`, `SELECT * FROM sessions WHERE thread_id = '{id}'` returns zero rows

---

- [ ] **Unit 4: Next.js proxy route `GET /api/sessions` and `POST /api/sessions`**

**Goal:** Add the frontend-to-backend proxy route so browser code never makes cross-origin calls.

**Requirements:** R9

**Dependencies:** Unit 2 (backend endpoints must exist first)

**Files:**
- Create: `frontend/src/app/api/sessions/route.ts`

**Approach:**
- Module-level `const AGENT_URL = process.env.AGENT_URL || "http://localhost:8123"` — identical to all existing proxy routes.
- `GET` handler: reads `user_id` from `req.nextUrl.searchParams.get("user_id")`. Constructs upstream URL using `new URL(`${AGENT_URL}/sessions`)`, then `url.searchParams.set("user_id", userId)` — the `URL` API handles encoding automatically. Returns `NextResponse.json(body, { status: res.status })`.
- `POST` handler: reads JSON body with `req.json()`, forwards as JSON to `${AGENT_URL}/sessions`. Returns `NextResponse.json(body, { status: res.status })`.
- Missing `user_id` on GET → return `NextResponse.json({sessions:[], source:"memory"}, {status:200})` rather than forwarding a broken request.
- This route is at `/api/sessions` (plural, no dynamic segment) — does not conflict with the existing `/api/session/[threadId]` (singular, dynamic segment).

**Patterns to follow:**
- `frontend/src/app/api/session/[threadId]/route.ts` — exact proxy shape including `await params`, `encodeURIComponent`, response passthrough
- `frontend/src/app/api/admin/skill-experiences/route.ts` — query param forwarding via `url.searchParams.set`

**Test scenarios:**
- GET with valid `user_id` → upstream called with correct encoded URL, response forwarded
- GET with missing `user_id` → returns `{sessions:[], source:"memory"}` without calling upstream
- POST with valid body → upstream called, response forwarded
- Upstream returns 500 → proxy forwards status unchanged (no swallowing)

**Verification:**
- `curl "http://localhost:3000/api/sessions?user_id=<encoded>"` returns the same response as the backend endpoint
- `curl -X POST http://localhost:3000/api/sessions -H "Content-Type: application/json" -d '{...}'` upserts successfully

---

- [ ] **Unit 5: Frontend dual-write in `sessions.ts`**

**Goal:** `saveSession()` and `updateSession()` fire `POST /api/sessions` when recovery-relevant fields change, without modifying their external API or adding write amplification.

**Requirements:** R7, R8

**Dependencies:** Unit 4 (proxy must exist before library calls it)

**Files:**
- Modify: `frontend/src/lib/sessions.ts`

**Approach:**
- Add an internal helper `postToBackend(session: RateSession): void` (fire-and-forget, no `await`) that calls `fetch("/api/sessions", { method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({...session fields mapped to snake_case DB columns...}) })`. Errors are caught and `console.warn`-ed — never thrown (R11 silent fallback).
- `saveSession(session)`: after the existing localStorage write, call `postToBackend(session)` unconditionally. `saveSession` is only called for meaningful state changes (it is not called on streaming token events).
- `updateSession(id, patch)`: after the existing `saveSession(merged)` call, check if `patch` contains any of `phase`, `s3Keys`, `fileNames`. If yes, `postToBackend` was already triggered by the `saveSession` call inside `updateSession` — no additional call needed. The field filter lives in `postToBackend` itself: only include `phase`, `s3_keys`, `file_names` in the POST body when any of those changed.
- `createSession()` already calls `saveSession()` internally — no change needed to `createSession`.
- Field name mapping: frontend `s3Keys` → backend `s3_keys`, `fileNames` → `file_names`, `agentType` → `agent_type`, `userId` → `user_id`, `userName` → `user_name`, `createdAt` → `created_at`.

**Patterns to follow:**
- Existing `saveSession` / `updateSession` in `frontend/src/lib/sessions.ts`
- Fire-and-forget fetch pattern (no `await`, error swallowed to `console.warn`)

**Test scenarios:**
- `createSession(...)` triggers one `POST /api/sessions` call (via the internal `saveSession` call)
- `updateSession(id, { phase: "plan_ready" })` triggers one `POST /api/sessions` call
- `updateSession(id, { downloadUrl: "..." })` does NOT trigger a `POST /api/sessions` call (not a recovery field)
- `updateSession(id, { fileNames: ["foo.pdf"] })` triggers one `POST /api/sessions` call
- Backend unavailable → `saveSession` / `updateSession` complete normally; error is `console.warn`-ed only; no exception thrown
- `createSession` then immediate `updateSession` → two separate POST calls (one per `saveSession` invocation), not one merged call

**Verification:**
- Network tab in browser devtools shows `POST /api/sessions` on session create and phase change
- No `POST /api/sessions` fires when only `downloadUrl` or `error` fields are updated
- Backend unavailability does not break the session workflow (app continues normally)

---

- [ ] **Unit 6: Dashboard loads sessions from backend and merges with localStorage**

**Goal:** The dashboard fetches the server session list on load and merges it with localStorage so sessions reappear after browser restart.

**Requirements:** R10, R11, R12

**Dependencies:** Unit 4 (proxy route), Unit 5 (dual-write ensures DB is populated)

**Files:**
- Modify: `frontend/src/app/dashboard/page.tsx`

**Approach:**
- Replace the synchronous `setSessions(getSessions())` call in the `useEffect` with an async flow:
  1. `setSessions(getSessions())` immediately (localStorage fast path — renders current known sessions instantly)
  2. Fetch `GET /api/sessions?user_id=${encodeURIComponent(user.id)}` — must use `encodeURIComponent` because `btoa(email)` produces URL-unsafe characters
  3. If response `source === "memory"` or fetch throws → keep localStorage state, no change, no error shown to user
  4. If response `source === "database"` and `sessions.length > 0` → merge: for each server session, upsert into the local list (server wins on `phase`, `file_names`, `s3_keys`; local `name` and `agentType` preserved if missing from server row); add server sessions not present locally; local-only sessions kept as-is
  5. `setSessions(merged)` and write merged list back to localStorage via `saveSession` for each updated entry
- The `handleDelete` handler already calls `fetch('/api/session/${id}', { method: "DELETE" })` and then `deleteSession(id)` — no change needed there; the backend Unit 3 change handles the DB delete.

**Patterns to follow:**
- `frontend/src/app/dashboard/page.tsx` existing `useEffect` structure
- `encodeURIComponent` usage from `frontend/src/app/api/session/[threadId]/route.ts`

**Test scenarios:**
- Browser restart → re-login → dashboard renders localStorage sessions immediately, then merges server sessions; previously created sessions appear
- Server returns `source: "memory"` (DB absent) → dashboard shows only localStorage sessions, no error shown
- Fetch throws (network error) → dashboard shows only localStorage sessions, no error shown to user
- Server returns sessions with updated `phase` for a known `thread_id` → local entry updated with server phase
- Server returns a `thread_id` not in localStorage → new entry added to dashboard list
- Empty localStorage + server has rows → all server sessions appear
- Empty localStorage + server returns `source: "memory"` → empty dashboard (expected)
- Delete from dashboard → row removed from both localStorage and DB (via existing `handleDelete` logic + Unit 3)

**Verification:**
- Clear localStorage, reload dashboard → session list is empty initially, then populates from DB within one render cycle
- Sessions created in a previous browser session reappear after browser restart and re-login with the same email

---

- [ ] **Unit 7: Document native Windows PostgreSQL setup in `CLAUDE.md`**

**Goal:** Developer can set up a local PostgreSQL instance on Windows without Docker and connect the app to it.

**Requirements:** R1, R2

**Dependencies:** None (can be done in parallel with any unit)

**Files:**
- Modify: `CLAUDE.md`

**Approach:**
- Add a new section "Local PostgreSQL (Windows, no Docker)" to the Commands section of `CLAUDE.md` covering:
  - Download PostgreSQL Windows installer from postgresql.org
  - During install: set a password for the `postgres` user, keep default port 5432
  - After install: open pgAdmin or psql and run `CREATE DATABASE rateagent;`
  - Set `DATABASE_URL=postgresql://postgres:<password>@localhost:5432/rateagent` in `backend/.env`
  - Run `make backend` — migrations run automatically on startup including `003_sessions.sql`
  - If `DATABASE_URL` is not set, the app runs in localStorage-only mode (no sessions table, no error)
- Note that `backend/.env` is git-ignored and must never be committed.

**Test scenarios:**
- Test expectation: none — documentation only

**Verification:**
- A developer following the instructions from scratch can start the backend with a working `DATABASE_URL` and see `003_sessions.sql` execute without error in the backend logs

---

## System-Wide Impact

- **Interaction graph:** `saveSession()` and `updateSession()` now have a network side-effect. Components that call these will fire `POST /api/sessions` on phase/file changes. Current callers: `NewSessionModal.tsx` (create + upload update), `session/[id]/page.tsx` (phase updates from agent state), `dashboard/page.tsx` (delete only — no change).
- **Error propagation:** Backend failures in the dual-write path are swallowed to `console.warn`. The user-facing session workflow is never interrupted by a backend write failure.
- **State lifecycle risks:** Race condition between localStorage fast-path render and async server merge on dashboard load — resolved by two-phase render (localStorage first, then merge and re-render). No flickering expected since localStorage data is a subset of server data after first save.
- **API surface parity:** The `DELETE /session/{thread_id}` backend endpoint now also deletes from the `sessions` table. The frontend `handleDelete` in `dashboard/page.tsx` already calls this endpoint — no frontend change needed for delete.
- **Integration coverage:** End-to-end scenario "create session, close browser, reopen, same sessions visible" must be manually verified — unit tests alone cannot prove this.
- **Unchanged invariants:** `frontend/src/lib/auth.ts` and the `btoa(email)` user ID are unchanged. LangGraph checkpointing via `AsyncPostgresSaver` is unchanged. The `session/[id]` page and CopilotKit reconnection via URL `[id]` param are unchanged.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| `DATABASE_URL` absent on first run (no DB set up yet) | `execute_query`/`execute_insert` already degrade silently; all endpoints return graceful responses |
| `btoa(email)` URL-unsafe chars corrupt `user_id` query param | `encodeURIComponent(userId)` enforced at every URL construction site (dashboard fetch + proxy GET handler) |
| Dashboard double-render flicker (localStorage → merged) | localStorage renders first synchronously; server merge fires in same `useEffect` — typically resolves in one tick |
| Phase staleness on recovered sessions | Documented accepted limitation in Scope Boundaries — stale phase only if browser closed mid-agent-turn |
| `DELETE /session/{thread_id}` + `sessions` table delete not atomic | Both are in the same asyncpg connection block; PostgreSQL deletes are fast; acceptable for this scope |
| Migration `003_sessions.sql` conflicts with a future `003_` migration | Only one `003_` migration slot — reserved by this plan |

## Documentation / Operational Notes

- `DATABASE_URL` must be set in `backend/.env` (never committed — already git-ignored via `backend/.env`).
- After installing PostgreSQL natively on Windows, create the `rateagent` database manually before starting the backend.
- `make backend` runs migrations automatically — no separate migration command needed.
- Sessions created before this migration deploy will not appear in the DB-backed list until they are opened and re-saved (the dual-write will backfill on next save).

## Sources & References

- **Origin document:** [docs/brainstorms/2026-05-04-session-persistence-requirements.md](docs/brainstorms/2026-05-04-session-persistence-requirements.md)
- Related code: `backend/src/db/connection.py`, `backend/main.py` lines 201–219, `frontend/src/lib/sessions.ts`, `frontend/src/app/dashboard/page.tsx`
- Proxy pattern: `frontend/src/app/api/session/[threadId]/route.ts`, `frontend/src/app/api/admin/skill-experiences/route.ts`
- Migration precedent: `backend/src/db/migrations/001_self_evolving.sql`, `backend/src/db/migrations/002_phase3_user_drift.sql`
