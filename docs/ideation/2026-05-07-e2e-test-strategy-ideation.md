---
date: 2026-05-07
topic: e2e-test-strategy
focus: end-to-end testing the agent flow from dashboard through to rate file download — validate each event, find missing pieces, assess production readiness
mode: repo-grounded
---

# Ideation: E2E Test Strategy

## Grounding Context

**Project shape:** FastAPI + LangGraph 1.0.1 + CopilotKit 1.56.3 + Next.js 16 + AWS Bedrock (Claude Sonnet 4.6) + Aurora PostgreSQL + S3

**Agent workflow phases (in order):**
`chat_node → ingest → plan → confirm (HITL) → extract → approve (HITL) → export → post-session review`

**Existing test coverage:**
- 5 backend unit test files (`test_agent_graph.py`, `test_chat_node.py`, `test_parser.py`, `test_cir.py`, `test_provenance.py`)
- 3 frontend pure-logic Jest tests (components with no CopilotKit hooks)
- Manual E2E runbook at `docs/E2E-TEST-RUNBOOK.md` — **steps 01-08 done, steps 09-15 never validated**
- No automated E2E test suite exists

**Critical gaps:**
1. Steps 09-15 (chat → plan confirm → extract → approve → export) have never been executed end-to-end
2. CopilotKit AG-UI testing tooling is a confirmed community gap; no official guidance exists
3. Bedrock `converse` API is not mocked by moto — tests must use `FakeListChatModel`
4. `pdf-reader-mcp` directory is not in the repo — `ingest_node` will raise `StopIteration` without a stub
5. No dependency preflight check — infra failures cause 50 cryptic test errors with no useful diagnosis

**Key leverage already in codebase:**
- `InMemorySaver` compatible with `AsyncPostgresSaver` API — swappable for HITL tests
- `FakeListChatModel` pattern established in `backend/tests/`
- `copilotkit_interrupt` patching pattern established (`new_callable=AsyncMock`)
- `_aws_env` autouse fixture patches both env var AND `AppConfig` singleton
- `moto` `@mock_aws` + `boto3.create_bucket` pattern for S3 route tests
- Playwright `page.route()` can intercept S3 presigned PUTs without real S3

---

## Ranked Ideas

### 1. Headless Full-Pipeline Walk with Auto-HITL
**Description:** A pytest async test that drives the complete LangGraph graph from `chat_node` through `post-session review` with no browser and no live AWS. Patch `copilotkit_interrupt` to auto-return `{"action": "confirmed"}` at the plan confirm node and `{"action": "approved"}` at the extraction approve node. Use `InMemorySaver` as the checkpointer, `FakeListChatModel` to supply deterministic plan/extraction responses, and the MCP stub from Idea 3 to supply ingest output. Assert: the graph reaches the `export` phase; the state contains a non-empty rate table; no exception propagates.
**Rationale:** This is the single most valuable test because steps 09-15 have never been validated. It exercises the complete graph routing logic, all state mutations, and the HITL checkpoint resume path — all invisible in unit tests. Once passing, it becomes the regression baseline that every future node change must not break. It is pure Python and runnable in under 10 seconds with no infra.
**Downsides:** Requires the MCP stub (Idea 3) to be implemented first. `FakeListChatModel` responses must match the schema expected by downstream nodes — getting the fixture shape right takes one iteration.
**Confidence:** 97%
**Complexity:** Medium
**Status:** Unexplored

---

### 2. Playwright Full E2E: Upload → Auto-HITL → Download
**Description:** A Playwright browser test covering the entire user journey: open the session page, expose the hidden file input, upload a fixture PDF, intercept the S3 presigned PUT with `page.route()` to return a fake 200 without a real bucket, wait for the plan HITL card to render, click "Approve", wait for the extraction approval card, click "Approve" again, then assert a file download link appears. Assert the final downloaded file is a non-empty Excel/CSV. Runs against a live backend with the MCP stub enabled.
**Rationale:** This is the only test that validates the complete user experience — including the AG-UI stream rendering, HITL card appearance, button clicks, and the download link. The manual runbook steps 09-15 have never been executed. Playwright `page.route()` removes the S3 CORS dependency. Together with Idea 1, this creates a two-layer E2E safety net: the headless graph test catches logic errors; the browser test catches UI rendering failures.
**Downsides:** Requires a running backend + frontend stack. LLM responses can take 60 seconds — poll in short loops (5s increments per the browser testing lessons in memory). Flakey against real Bedrock; pair with `USE_INLINE_PDF` flag and a test-mode that uses `FakeListChatModel` at the HTTP level.
**Confidence:** 93%
**Complexity:** Medium–High
**Status:** Unexplored

---

### 3. MCP Tool-Call Stub (Canned Fixture Layer)
**Description:** Add a `USE_INLINE_PDF=true` env var (as proposed in the prior gap audit). When set, `ingest_node` calls an in-process function that returns a canned `{"doc_id": "...", "tables": [...]}` fixture instead of connecting to `pdf-reader-mcp` over HTTP. Store the fixture JSON in `backend/tests/fixtures/ingest_fixture.json`. No Docker, no MCP server process required. All other tests (Idea 1, 2, 6) depend on this.
**Rationale:** Without this, `ingest_node` raises `StopIteration` whenever `pdf-reader-mcp` is absent — which is always true in CI. This single env flag unblocks every automated test that touches the ingest-through-export path. It is a prerequisite for all other E2E ideas. It does not abandon the MCP architecture for production.
**Downsides:** Two code paths for PDF parsing. The inline fixture must match the shape of a real MCP tool response. Must be verified against `backend/src/parser/pdf_parser.py` output shape.
**Confidence:** 96%
**Complexity:** Low
**Status:** Unexplored

---

### 4. Dependency Preflight Harness
**Description:** A session-scoped pytest fixture that runs before any E2E test and pings every external dependency: Postgres (`SELECT 1`), PDF MCP (`:5001/health`), Excel MCP (`:8017/health`), FastAPI backend (`:8123/health`), and a presigned URL round-trip (1-byte S3 PUT via moto). If any check fails, the fixture marks the entire E2E suite as `pytest.skip()` or `xfail` with the specific dependency name. Takes under 5 seconds and prevents 50 cryptic cascading failures.
**Rationale:** BUG-001 (stale uvicorn), BUG-005 (S3 CORS), BUG-006 (422 from `/upload-complete`) are all dependency-availability failures misdiagnosed as code bugs. The manual runbook lists these as known gotchas but developers running the suite locally still waste time on them. A preflight harness turns "why are 47 tests failing?" into "Postgres is down." Compound leverage: this pays off every time anyone runs the E2E suite.
**Downsides:** Adds 5 seconds to the cold-start time of every E2E run. Must be maintained as the set of dependencies changes.
**Confidence:** 94%
**Complexity:** Low
**Status:** Unexplored

---

### 5. Phase Enum Drift CI Gate
**Description:** Add one shell command to the CI config: `python scripts/generate_phases.py && git diff --exit-code frontend/src/lib/phases.ts`. If the generated output differs from what is committed, CI fails with a clear message: "Phase enum out of sync — run `make generate-phases` and commit." Takes under 10 lines in the CI config. Optionally add a pytest test that imports `backend/src/agent/state.py`'s `Phase` enum and parses `frontend/src/lib/phases.ts` as text, asserting exact membership parity.
**Rationale:** Two confirmed missing phases in the prior gap audit (`plan_generating`, `exporting`) caused the frontend to go blank during the two most critical workflow moments. The codegen step is manual and the first thing forgotten during a fast iteration. This CI gate makes the drift detectable in under 10 seconds. Once added, the class of bug is permanently prevented.
**Downsides:** Generated file must be committed (not gitignored). Adds a dependency on `scripts/generate_phases.py` being idempotent (it already is, per codebase review).
**Confidence:** 95%
**Complexity:** Low
**Status:** Unexplored

---

### 6. Correction Counter / start_over_node Boundary Test
**Description:** A pytest async test that drives the graph to the `confirm` HITL node with `InMemorySaver`, then injects correction payloads in a loop 10 times (using `Command(resume={"action": "corrections", "text": "wrong"})` or equivalent). Assert: on the 10th correction the graph routes to `start_over_node`; the session state is marked terminal; no 11th correction is accepted. Also assert the happy-path variant: correct on attempt 9, confirm on attempt 10 — the agent should NOT start over.
**Rationale:** The 10-correction escape hatch is explicitly documented in CLAUDE.md but has zero automated test coverage. An off-by-one or a missing edge would leave a production user trapped in an infinite correction loop with no escape. This boundary is easy to test in isolation and takes minutes to write using the `InMemorySaver` pattern.
**Downsides:** Requires the graph to be invoked 10+ times sequentially in one test — slower than a unit test but still fully headless.
**Confidence:** 91%
**Complexity:** Low–Medium
**Status:** Unexplored

---

### 7. Post-Session Reviewer Isolation Test
**Description:** Instantiate each module in `backend/src/agent/reviewers/` directly (not through the graph) with a minimal fixture `AgentState` representing a completed export. Assert: each reviewer produces structured output without hitting any external service; no exception propagates; if `DATABASE_URL` is set, a row is written to `skill_experiences`. Parameterize over the reviewer list so any new reviewer is automatically included in coverage.
**Rationale:** Post-session reviewers are fire-and-forget — a crashing reviewer must not propagate to the main graph thread. These reviewers also drive the self-evolving skill loop (`skill_experiences`, `skill_drafts`). Currently they have zero test coverage. Isolation tests run in milliseconds with no infra beyond a connection to a test database.
**Downsides:** Requires constructing a realistic `AgentState` fixture. If reviewers have hidden side effects (e.g., calling Bedrock), those calls must be patched.
**Confidence:** 89%
**Complexity:** Low
**Status:** Unexplored

---

## Rejection Summary

| Idea | Reason Rejected |
|------|----------------|
| Backend SSE httpx contract test | Redundant once Playwright E2E validates the full stream end-to-end |
| Frontend MSW SSE Jest/RTL test | CopilotKit provider chain is too hard to mock in Jest without a near-full integration setup; Playwright is more reliable at comparable complexity |
| MSW mid-stream chaos / truncation | Niche chaos test; lower priority before the happy path is automated |
| botocore Stubber as Bedrock fixture | Infrastructure overhead not a test; FakeListChatModel already solves the LLM isolation problem cleanly |
| VCR cassette for Bedrock drift detection | Requires one real AWS call to record; adds network dependency; cassette staleness is its own maintenance burden |
| Bedrock message array shape validator | Tests external API contract, not app code; low ROI relative to effort |
| Golden dataset extraction accuracy suite | High setup cost for fixture PDFs; accuracy evaluation is phase 2 work after the pipeline is reliably runnable |
| PostgreSQL kill-and-resume (10x) | Tests LangGraph internals more than app code; expensive to orchestrate locally; real-database round-trip covered by existing AsyncPostgresSaver tests |
| Per-node contract tests | Partially covered by existing unit test suite; residual gaps are lower priority than getting the integration layer tested |
| Session provider context isolation (BUG-002) | Narrow regression test for a single already-fixed bug; not worth the CopilotKit mock complexity |
| S3 export black hole | Valid but better as one assertion inside Idea 1 (headless pipeline walk) rather than a standalone test |
| Phase transition audit trail | Concept is sound but subsumed by Idea 1 (headless walk) + Idea 7 (reviewer isolation) together |
| Golden-state injection for steps 09-15 | Subsumed by Idea 1 — InMemorySaver snapshot injection achieves the same goal more cleanly |
| Per-MCP-call semantic mismatch tests | Interesting but niche; the MCP stub (Idea 3) is the right first step |
