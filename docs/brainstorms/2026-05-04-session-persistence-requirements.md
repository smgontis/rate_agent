---
date: 2026-05-04
topic: session-persistence
---

# Session Persistence — Fix C (Backend Session Registry)

## Problem Frame

Every time the browser is restarted or localStorage is cleared, users lose their entire session list. The underlying session data is safe in PostgreSQL (Aurora/local), but the app has no way to look it up because the only index — the list of session UUIDs — lived exclusively in `localStorage`.

The auth system (`frontend/src/lib/auth.ts`) is also localStorage-based, but the user ID is deterministic (`btoa(email)`), so after re-login the same user ID is recovered automatically — sessions can be re-associated.

## Requirements

**PostgreSQL Setup (Native Windows, No Docker)**
- R1. The `README` or `CLAUDE.md` must document how to install PostgreSQL natively on Windows and set `DATABASE_URL` in `backend/.env`.
- R2. The app must continue to fall back to in-memory `MemorySaver` when `DATABASE_URL` is absent, so the change does not break zero-config local development.

**Backend Session Registry**
- R3. A new `sessions` table must be added to PostgreSQL (migration `003_sessions.sql`) storing: `thread_id`, `user_id`, `name`, `user_name`, `agent_type`, `phase`, `file_names`, `s3_keys`, `created_at`, `updated_at`.
- R4. A `POST /sessions` endpoint must upsert a session row — called on session creation and on every phase/metadata update.
- R5. A `GET /sessions?user_id={id}` endpoint must return all session rows for the given user, ordered by `created_at DESC`.
- R6. Extend the existing `DELETE /session/{thread_id}` handler in `backend/main.py` — add `DELETE FROM sessions WHERE thread_id = $1` before the handler returns. Do not create a new route.
- R3 note: `003_sessions.sql` must include `UNIQUE (thread_id)` (required for upsert ON CONFLICT) and `CREATE INDEX ON sessions(user_id, created_at DESC)` (required for efficient `GET /sessions?user_id=` queries).

**Frontend Dual-Write**
- R7. `saveSession()` in `frontend/src/lib/sessions.ts` must call `POST /api/sessions` (upsert) only when `phase`, `file_names`, or `s3_keys` change — the fields needed for dashboard recovery. `createSession()` already delegates to `saveSession()` and does not need a separate call.
- R8. `updateSession()` must call `POST /api/sessions` only when it patches `phase`, `file_names`, or `s3_keys` — not on every localStorage write, to avoid write amplification during streaming events.
- R9. A new Next.js proxy route `frontend/src/app/api/sessions/route.ts` must be created **before** R7/R8 changes land. It forwards `GET` and `POST` to the backend — consistent with the existing thin-proxy pattern for `DELETE /session/{id}`. The `GET` handler must forward the `user_id` query parameter to the upstream URL.

**Dashboard Recovery**
- R10. On dashboard load, `GET /api/sessions?user_id={id}` must be called. The result must be merged with any sessions already in localStorage (server wins on conflict for the same `thread_id`).
- R11. If the backend call fails (network error or `DATABASE_URL` not set), the dashboard must fall back gracefully to localStorage only — no error shown to the user.
- R12. After a browser restart, a user who re-logs in with the same email must see all their previous sessions in the dashboard without any manual recovery step.

## Success Criteria
- Restart the browser, re-login with the same email → dashboard shows all previous sessions.
- Open `/session/{id}` directly after a browser restart → session loads normally (already works; no regression).
- If `DATABASE_URL` is not set, the app starts and behaves exactly as before (localStorage only).
- Deleting a session from the dashboard removes it from both localStorage and the database.

## Scope Boundaries
- **Out of scope:** Real authentication / JWT tokens — the existing `btoa(email)` user ID approach is unchanged.
- **Out of scope:** Session sharing across users or public session URLs.
- **Out of scope:** Migrating historical sessions that existed before this migration — they will not appear in the DB-backed list until they are opened and re-saved.
- **Phase writeback clarification:** The `phase` column in the `sessions` table is populated exclusively via the frontend dual-write path (R7/R8 via `saveSession()`). The LangGraph agent does not write to the sessions table directly. As a result, if the browser closes mid-session before the agent's final phase transition is written to localStorage, the recovered session may display a stale phase. This is a known, accepted limitation of this scope.

## Key Decisions
- **Deterministic user ID (`btoa(email)`) is sufficient for DB association.** The same email always maps to the same ID, so post-login recovery works without storing the user in the DB.
- **Dual-write (localStorage + DB) rather than DB-only.** Keeps the app working offline and avoids breaking any code that currently reads from localStorage. DB is additive.
- **Native Windows PostgreSQL installer** over Docker or cloud Neon. User prefers local install; works offline; same connection format as Aurora in production.
- **Upsert on every `saveSession()` call.** Simpler than event-driven hooks; ensures the DB is always current.

## Dependencies / Assumptions
- `DATABASE_URL` format: `postgresql://postgres:{password}@localhost:5432/rateagent` — user must create the database after installing PostgreSQL.
- Migration `003_sessions.sql` runs on backend startup via `run_migrations()` in `backend/src/db/connection.py` — already idempotent by design.
- The `execute_query` and `execute_insert` helpers in `backend/src/db/connection.py` are sufficient for the new endpoints — no ORM needed.

## Outstanding Questions

### Deferred to Planning
- [Affects R10][Technical] Exact merge strategy when the same `thread_id` exists in both localStorage and the DB with different `phase` values — server-wins is the default, but confirm during planning.
- [Affects R3][Technical] Whether `file_names` and `s3_keys` should be stored as `TEXT[]` or `JSONB` — either works; decide based on what asyncpg handles most cleanly for the existing patterns.

## Deferred / Open Questions

### From 2026-05-04 review

- **GET /sessions has no auth — any caller can enumerate any user's sessions** — Backend Session Registry R5 (P0, security+adversarial, confidence 1.00)

  `GET /sessions?user_id={btoa(email)}` is unauthenticated. `btoa` is trivially reversible — any caller who knows a target's email can retrieve their full session list including `s3_keys`. The threat model changes when data moves to a server endpoint; deferring real auth does not defer the enumeration risk. Requires either an explicit accepted-risk note (internal-network-only deployment) or a minimum server-side ownership check before implementation.

  <!-- dedup-key: section="backend session registry r5" title="get sessions has no auth any caller can enumerate any users sessions" evidence="R5: 'A GET /sessions?user_id={id} endpoint must return all session rows for the given user'" -->

- **Historical sessions scope contradicts "all previous sessions" success criterion** — Success Criteria (P1, adversarial+product-lens, confidence 1.00)

  The success criterion says "dashboard shows all previous sessions" after re-login, but the scope boundary says historical sessions won't appear until individually re-opened. For any user who had sessions before deployment, the success criterion cannot be met. Resolve before implementation: either add a one-time backfill (POST /sessions for every localStorage thread_id missing from the server response) or revise the success criterion to say "sessions created after this migration" and add a user-facing notice.

  <!-- dedup-key: section="success criteria" title="historical sessions scope contradicts all previous sessions success criterion" evidence="'Migrating historical sessions that existed before this migration — they will not appear in the DB-backed list until they are opened and re-saved.'" -->

- **POST /sessions upsert accepts arbitrary user_id from client** — Backend Session Registry R4 (P1, security, confidence 0.92)

  If `user_id` is a client-supplied value in the POST body, any caller can create or overwrite a session row owned by another user by forging a different `user_id`. The proxy must inject `user_id` server-side rather than reflecting the browser-submitted value, or an explicit accepted-risk note is required.

  <!-- dedup-key: section="backend session registry r4" title="post sessions upsert accepts arbitrary user id from client" evidence="R4: 'A POST /sessions endpoint must upsert a session row'" -->

- **R11 silent failure conflates DB-absent vs DB-failing cases** — Dashboard Recovery R11 (P1, product-lens+adversarial, confidence 0.90)

  `DATABASE_URL` absent (feature not enabled, silent fallback correct) and DB reachable but call fails (unexpected — user cannot tell persistence is broken) are treated identically by R11. A user experiencing intermittent backend failures will believe sessions are safe; clearing localStorage then loses data permanently. Split into two cases: (a) absent → silent; (b) runtime failure → non-blocking indicator. Also specify `POST /sessions` returns `{"persisted": false}` with 200 when `DATABASE_URL` is absent so the dual-write path can detect degraded mode.

  <!-- dedup-key: section="dashboard recovery r11" title="r11 silent failure conflates db absent vs db failing cases" evidence="'If the backend call fails (network error or DATABASE_URL not set), the dashboard must fall back gracefully to localStorage only'" -->

- **user_id query param is URL-unsafe (btoa produces +/= characters)** — Requirements R5/R10 (P1, feasibility, confidence 0.75)

  `btoa(email)` produces base64 that includes `+`, `/`, and `=` — all URL-unsafe. Passing this as a raw query parameter in `GET /sessions?user_id={id}` will silently truncate or corrupt IDs. All call sites constructing this URL must use `encodeURIComponent(userId)`.

  <!-- dedup-key: section="requirements r5r10" title="user id query param is url unsafe btoa produces characters" evidence="btoa(email) produces base64 that includes '+', '/', '=' characters which are not URL-safe" -->

## Next Steps
-> `/ce-plan` for structured implementation planning
