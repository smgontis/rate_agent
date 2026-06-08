---
title: "feat: Generative UI Chat Interface for Insurance Rate Extraction"
type: feat
status: active
date: 2026-04-21
origin: docs/brainstorms/2026-04-21-generative-ui-chat-interface-requirements.md
---

# feat: Generative UI Chat Interface for Insurance Rate Extraction

## Overview

Build a two-phase (Plan → Execute) conversational interface where an extraction agent proposes an Extraction Plan before acting, renders extracted rate tables inline via CopilotKit v2 generative UI, enables per-cell source tracing back to PDF/Excel, and gates LifePRO CSV export to S3 on explicit actuary approval. The system replaces the current zero-visibility pipeline where actuaries receive a CSV and hope it is correct.

This plan covers the full stack: backend data-layer prerequisites (CIR, Provenance Sidecar, Carrier YAML), a LangGraph FastAPI agent wired to CopilotKit via the AG-UI protocol, and a greenfield Next.js + CopilotKit v2 frontend.

## Problem Frame

Actuaries receive extracted rate CSVs with no visibility into how data was produced. Errors surface only after LifePRO import fails or an analyst catches a wrong rate downstream. Three root causes: (1) no intermediate data contract (CIR) decoupling parsing from output formatting, (2) no per-cell provenance linking output rates back to source PDF/Excel locations, (3) no user-facing interface for review, correction, and explicit approval before export. (see origin: docs/brainstorms/2026-04-21-generative-ui-chat-interface-requirements.md)

## Requirements Trace

- R1. Actuary uploads PDF or Excel in chat interface.
- R2. File saved to S3 input bucket; parsed via opendataloader-pdf hybrid (PDF) or MCP Excel tool (Excel).
- R3. Parsing is async; agent notifies actuary in chat when ready.
- R4. Summary Card component: doc name, page/sheet count, tables detected, rate types per table, confidence score.
- R5. Summary Card rendered as CopilotKit interactive component, not plain text.
- R6. Extraction Plan: per-table rate type, carrier config used, column-to-field mapping.
- R7. Agent does not extract until actuary explicitly confirms the plan.
- R8. Correction loop: actuary corrections → plan revision → re-present, until confirmed.
- R9. Unknown rate type or column mapping → agent asks clarifying question(s) before including table in plan.
- R10. Rate Table: interactive, sortable, full data visible.
- R11. Validation summary: total rows, flagged count, reason per flag.
- R12. Flagged rows visually highlighted with row-level color indicator.
- R13. Every rate cell is clickable.
- R14. Click → Source Preview: PDF (file, page, bbox coords, confidence) or Excel (file, sheet, cell ref, confidence, surrounding mini-table with source cell highlighted).
- R15. Source Preview rendered as CopilotKit component inline in chat.
- R16. Rate Table includes Approve and Export button.
- R17. On approval, agent generates LifePRO CSV and saves to S3 output bucket.
- R18. Agent renders download button in chat linking to output file in S3.
- R19. Approval is all-or-nothing per document.
- R20. Unknown format mid-extraction → agent stops and asks before proceeding; never guesses silently.
- R21. Actuary answers written back into carrier YAML config; same question never asked twice per carrier.
- R22. Progress indicator in chat during every async operation > 2 seconds.

## Scope Boundaries

- No inline cell editing; corrections are made via chat for re-extraction.
- No partial row approval; one approval per document.
- No developer-facing debug view in v1.
- LifePRO import is out of scope; output is a CSV in S3.
- No email or push notification; session is synchronous in the chat window.
- No session failure recovery beyond a plain-text error message in chat with a "Try again" action.
- One document per session; second upload before session completion is rejected with an error message.

### Deferred to Separate Tasks

- Authentication and authorization for the chat interface: separate planning task before UI goes to production.
- Validation Rule Library with SPC-calibrated rate checks (Idea 5 in ideation doc): v1 includes basic LifePRO column conformance rules only; SPC self-calibration is a future sprint.
- Extraction Fingerprint Store + Auto-Routing (Idea 7): future iteration.
- Row-level override for corrections: natural v2 unlock if all-or-nothing approval causes abandonment at high rates.

## Context & Research

### Relevant Code and Patterns

- `pdf_parser.py` — existing PDF parser. `_parse_table()` discards bounding boxes but the raw opendataloader-pdf JSON output contains full per-cell `"bounding box": [x1, y1, x2, y2]` and `"page number"` at every level. Extension is a targeted change to `_parse_table()`.
- `ref projects/exl-genai-productconfig-rate-extraction/lambda_function.py` — S3 boto3 pattern: `boto3.client('s3')`, `get_object`, `put_object`. Output bucket via `OUTPUT_BUCKET` env var (default `gen-ai-dev-team`). Output key pattern: `{prefix}{base_name}_{sheet}_{timestamp}.csv`.
- `ref projects/exl-genai-productconfig-rate-extraction/data_type_identifier.py` — pattern-matching classifier (no LLM); hardcoded constants per processor. This is what the Carrier YAML engine replaces.
- `ref projects/exl-genai-productconfig-rate-extraction/base_processor.py` — `BaseProcessor` ABC with `process_dataframe()` / `process_excel_sheet()`. Reusable transformation logic callable as agent tools.
- `_bmad-output/brainstorming/brainstorming-session-2026-04-15-001.md` — Arch #3 (batch clarifying questions as a structured question block), named duration patterns (first_duration_zero, forward_fill, last_duration_repeat), composite plan code builders, Pathway FYP/TY2P commission axes.
- `docs/ideation/2026-04-21-rate-extraction-pipeline-ideation.md` — Idea 1 (CIR), 2 (YAML config), 3 (multi-page stitching), 6 (Provenance Sidecar), 8 (Generative UI). Dependency chain: CIR → Rate Table rendering; Sidecar → Source Preview; YAML config → HITL write-back.

### Institutional Learnings

- LAI-866 Lambda uses `signal.SIGALRM` for timeouts — Linux-only syscall. All development and CI for code that imports or co-deploys with the Lambda must run in Linux containers (Docker/WSL2). Windows-local integration testing will fail.
- LAI-866 DynamoDB `update_job_status(uuid, status, message)` pattern is the team's established async job-state tracker. The R22 progress indicator can read from this table rather than inventing a separate polling channel (if the new agent calls the existing Lambda).
- LAI-866 Bedrock: `ChatBedrockConverse.with_structured_output(PydanticModel, include_raw=True)` + `safe_json_parse()` trailing-comma fix is the team's proven LLM structured-output pattern. Carry forward `include_raw=True` for fallback. AWS credentials via IAM role profile.
- Pathway extraction: FYP/TY2P and A/B/C/D commission-option axes must be accommodated in the CIR schema from day one.
- `previous_table_id` / `next_table_id` are already captured in `pdf_parser.py` output — multi-page table stitching is a ~20-line addition.

### External References

- CopilotKit v2 skill (`skills/copilotkit/`): authoritative API — `useFrontendTool`, `useHumanInTheLoop`, `useRenderToolCall`, `useAgent`, `useInterrupt`, `CopilotKitProvider`, `CopilotChat`.
- LangGraph fundamentals skill (`skills/langgraph-fundamentals/`): `CopilotKitState`, `StateGraph`, `Command`, `MemorySaver`, `RetryPolicy`.
- Integration reference: `skills/copilotkit/skills/copilotkit-integrations/references/integrations/langgraph.md` — `LangGraphAGUIAgent` (Python server), `LangGraphHttpAgent` (TS runtime proxy), `add_langgraph_fastapi_endpoint`.
- Python packages: `copilotkit==0.1.74`, `ag-ui-langgraph==0.0.22`, `langgraph==1.0.1`, `fastapi==0.115.12`, `langchain-aws` (`ChatBedrockConverse`).
- NPM packages: `@copilotkit/react`, `@copilotkit/runtime`, `@copilotkit/runtime/langgraph` (`LangGraphHttpAgent`).
- AWS: credentials via IAM role profile (no hardcoded keys). Model via `BEDROCK_MODEL_ID` env var — user to provide exact ID before Unit 5.

## Key Technical Decisions

- **LangGraph over Google ADK**: `ag-ui-langgraph` has tighter CopilotKit integration, better documentation in local skills, and active release cadence (0.0.22 in local skill). Use self-hosted FastAPI pattern (not LangGraph Platform) to stay consistent with existing Lambda + boto3 architecture and avoid managed-service dependency.
- **Browser-direct S3 presigned PUT for uploads**: Frontend requests a presigned PUT URL from the backend, uploads directly to S3, then notifies the backend with the S3 key. Avoids proxying large PDF/Excel files through the agent server, consistent with team's IAM `s3:PutObject` pattern. Backend must set S3 bucket CORS policy for `PUT` from the frontend origin.
- **Batch clarifying questions at plan time (R9)**: All unknown mappings for a document are surfaced as a single structured question block before the plan is presented — not serial one-at-a-time. Reconciles R9 with Arch #3 from the brainstorming session. Reduces wait cycles for multi-table documents.
- **Restart on mid-extraction stop (R20)**: When the agent stops mid-extraction for an unknown mapping, the actuary answers and extraction restarts from the beginning. No checkpoint/resume mechanism exists in the current architecture. Re-extraction time must be monitored; resume-from-point is a natural v2 enhancement if times exceed ~60s.
- **10-iteration correction loop cap**: After 10 plan revision cycles without confirmation, the agent presents a "start over" prompt and disables further correction. Prevents infinite waiting state.
- **24-hour presigned URL for download (R18)**: Download button uses a presigned GET URL with 24h TTL. Backend refresh endpoint regenerates the URL if the actuary returns after expiry. Avoids a CloudFront dependency while keeping URLs time-limited.
- **File-level advisory lock for YAML write-back (R21)**: Lock acquired before writing, queued if held. Last confirmed write wins; no merge strategy in v1. Concurrent conflict is logged but not surfaced to the actuary.
- **`useHumanInTheLoop` for plan confirmation and approval gates**: Both the "confirm extraction plan" gate (R7) and the "approve and export" gate (R16/R19) are implemented as `useHumanInTheLoop` actions, blocking the LangGraph graph until `respond()` is called. This is the authoritative v2 CopilotKit HITL pattern.
- **`useAgent` for streamed progress state**: Phase transitions (`idle → parsing → plan_ready → extracting → review_ready → approved → exported`) are driven by `copilotkit_emit_state` on the backend and read via `useAgent` on the frontend. Components render based on `state.phase`, not local React state.
- **Confidence score definition**: Aggregate of per-table detection confidence scores from opendataloader-pdf output, normalized 0–100. Score ≥ 80: "High". 60–79: "Medium". < 60: "Low" with a warning label in the Summary Card prompting actuary to review the plan carefully.
- **Missing bbox graceful degradation**: If a rate cell has no provenance record in the Sidecar, clicking it renders "Source reference unavailable for this cell" instead of failing silently or throwing an error (resolves flow analysis gap C4).
- **Upload control disabled after first file**: After the first file is accepted, the upload control is disabled for the session. If the actuary attempts a second upload via drag-and-drop, the agent replies in chat: "This session already has an active document. Complete or reset the current session before uploading a new file." (resolves flow analysis gap Q10).

## Open Questions

### Resolved During Planning

- **Q1 (correction loop termination)**: 10-iteration cap then start-over prompt. Recorded in Key Technical Decisions.
- **Q2 (mid-extraction stop recovery)**: Restart from beginning. No checkpoint mechanism exists. Recorded in Key Technical Decisions.
- **Q3 (missing bbox for a cell)**: Render "Source reference unavailable for this cell." Recorded in Key Technical Decisions.
- **Q4 (confidence score definition)**: Aggregate of opendataloader-pdf table detection scores, 0–100, three-tier label. Recorded in Key Technical Decisions.
- **Q5 (YAML write-back concurrency)**: File-level advisory lock. Recorded in Key Technical Decisions.
- **Q6 (serial vs batch clarifying questions)**: Batch. Recorded in Key Technical Decisions.
- **Q7 (terminal error rendering)**: Agent renders plain-text error message in chat with a "Try again" in-chat action. No re-upload required for parsing/extraction errors; full page refresh required only for fatal session state corruption.
- **Q8 (approve with flagged rows)**: Approval is allowed but a confirmation dialog shows flagged row count and requires explicit acknowledgment before export proceeds. Implemented as a second `useHumanInTheLoop` step inside the approval flow.
- **Q9 (download button URL)**: 24h presigned GET URL with backend refresh endpoint. Recorded in Key Technical Decisions.
- **Q10 (second upload enforcement)**: Upload control disabled after first file; chat rejection message if attempted again. Recorded in Key Technical Decisions.
- **S3 upload path (R2)**: Browser-direct presigned PUT. Recorded in Key Technical Decisions.
- **Excel Source Preview range (R14)**: ±2 rows and columns surrounding the source cell as the default mini-table range.

### Deferred to Implementation

- Exact presigned URL generation API path and IAM role ARN for the new input/output buckets: depends on infrastructure provisioning separate from this plan.
- CIR schema field names and JSON structure for the Declared Interest Rates output type: Pathway FYP/TY2P is resolved (maps to existing schemas). Declared Interest field names (e.g., `investment_code`, `rate_duration_period_code`) should be validated against the LifePRO template in `output format/` before Unit 1 is marked complete.
- Exact Bedrock model ID (e.g. `us.anthropic.claude-sonnet-4-6-...`): user will provide before Unit 5 sprint. Use `BEDROCK_MODEL_ID` env var as placeholder. AWS credentials via IAM role profile — no API key needed.
- Exact YAML schema grammar for carrier configs: design iteratively starting from the two known carriers in ref projects. Full grammar specification is an implementation-time deliverable.
- Whether the opendataloader-pdf MCP server runs as a Docker sidecar or a separate managed service: infrastructure decision that does not block agent or frontend design.
- Excel MCP server transport configuration (Streamable HTTP vs stdio): Streamable HTTP is recommended for remote deployments; exact `EXCEL_FILES_PATH` and S3-mounting strategy are infrastructure decisions.

## Output Structure

```
LAI-1393/
├── backend/
│   ├── pyproject.toml
│   ├── main.py                          (FastAPI entrypoint)
│   ├── src/
│   │   ├── agent/
│   │   │   ├── graph.py                 (LangGraph StateGraph)
│   │   │   ├── state.py                 (AgentState extending CopilotKitState)
│   │   │   ├── nodes/
│   │   │   │   ├── ingest.py            (upload receipt, async parse trigger)
│   │   │   │   ├── plan.py              (Summary Card, Extraction Plan generation)
│   │   │   │   ├── extract.py           (CIR build, validation)
│   │   │   │   └── export.py            (CSV generation, S3 output)
│   │   │   └── tools/
│   │   │       └── s3.py                (presigned URL generation, upload notification)
│   │   ├── cir/
│   │   │   ├── schema.py                (CIR rate atom dataclass / Pydantic model)
│   │   │   └── producer.py              (carrier YAML → CIR converter)
│   │   ├── parser/
│   │   │   └── pdf_parser.py            (extended parser with bbox capture)
│   │   ├── config/
│   │   │   ├── engine.py                (carrier YAML resolver)
│   │   │   ├── lock.py                  (advisory lock for write-back)
│   │   │   └── carriers/               (per-carrier YAML files)
│   │   ├── provenance/
│   │   │   └── sidecar.py               (per-rate-atom provenance record builder)
│   │   └── validation/
│   │       └── rules.py                 (LifePRO column conformance rules)
│   └── tests/
│       ├── test_cir.py
│       ├── test_parser.py
│       ├── test_config.py
│       ├── test_provenance.py
│       └── test_agent_graph.py
└── frontend/
    ├── package.json
    ├── src/
    │   ├── app/
    │   │   ├── layout.tsx               (CopilotKitProvider wrapping)
    │   │   ├── page.tsx                 (main chat page)
    │   │   └── api/copilotkit/route.ts  (CopilotRuntime + LangGraphHttpAgent)
    │   ├── components/
    │   │   ├── FileUpload.tsx
    │   │   ├── SummaryCard.tsx
    │   │   ├── ExtractionPlanCard.tsx
    │   │   ├── RateTable.tsx
    │   │   └── SourcePreview.tsx
    │   └── hooks/
    │       ├── useAgentActions.ts       (useFrontendTool, useHumanInTheLoop registrations)
    │       └── useRateSession.ts        (useAgent state subscription)
    └── tests/
        └── components/
```

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for review, not implementation specification. The implementing agent should treat it as context, not code to reproduce.*

```mermaid
sequenceDiagram
    participant A as Actuary (Browser)
    participant F as Next.js Frontend
    participant R as CopilotKit Runtime (Next.js API)
    participant G as LangGraph Agent (FastAPI)
    participant S as AWS S3
    participant P as opendataloader-pdf

    A->>F: Upload file (drag/click)
    F->>R: POST /api/upload-url (filename, contentType)
    R->>G: forward to agent tools/s3.py
    G-->>F: { presignedPutUrl, s3Key }
    F->>S: PUT file directly (presigned URL)
    F->>R: POST /api/upload-complete { s3Key, threadId }
    G->>S: head_object (verify upload)
    G->>P: parse document (async, hybrid mode)
    G-->>F: STATE_SNAPSHOT phase=parsing (useAgent progress)
    P-->>G: structured JSON with bboxes
    G-->>F: STATE_SNAPSHOT phase=plan_ready + Summary Card data
    F->>A: Render SummaryCard (useRenderToolCall)

    Note over G,F: Batch clarifying questions if unknowns found
    G-->>F: useHumanInTheLoop "confirmPlan"
    A->>F: Confirm / Correct plan
    F-->>G: respond("confirmed" | corrections)

    G->>G: Extract rates → CIR → Validate
    G-->>F: STATE_SNAPSHOT phase=extracting (progress)
    G-->>F: STATE_SNAPSHOT phase=review_ready + Rate Table data
    F->>A: Render RateTable (useRenderToolCall)

    A->>F: Click cell → Source Preview
    F->>G: useFrontendTool "requestSourcePreview" { rateAtomId }
    G-->>F: provenance record (bbox / cell ref)
    F->>A: Render SourcePreview inline

    G-->>F: useHumanInTheLoop "approveAndExport"
    A->>F: Approve (with flagged row acknowledgment if needed)
    F-->>G: respond("approved")
    G->>G: Generate LifePRO CSV
    G->>S: put_object (output bucket)
    G->>G: generate_presigned_url (24h GET)
    G-->>F: STATE_SNAPSHOT phase=exported + download URL
    F->>A: Render download button
```

## Implementation Units

### Phase 1: Data Layer Prerequisites

---

- [ ] **Unit 1: CIR Schema and Rate Atom Type Definitions**

**Goal:** Define the canonical intermediate representation that all source formats (PDF/Excel/carrier) are coerced into before LifePRO CSV rendering. This is the data contract that Phase 2 extraction nodes produce and validation consumes.

**Requirements:** R10, R11, R17 (all depend on CIR as data source)

**Dependencies:** None

**Files:**
- Create: `backend/src/cir/schema.py`
- Test: `backend/tests/test_cir.py`

**Approach:**
- Define a `RateAtom` Pydantic model covering all three LifePRO output schemas: Age-Duration (`rate_id, rate_type, age, gender, band, uw_class, duration, rate`), Attained/Issue Age (`rate_id, rate_type, gender, band, uw_class, age, rate`), Declared Interest (`rate_id, rate_type, rule, effective_date, start_date, declared_rate, investment_code, rate_duration_period_code, duration, multiplier`).
- Include a `provenance_id` foreign key on every `RateAtom` linking to the Provenance Sidecar record (Unit 4). This is a nullable field in v1; null means provenance unavailable for that atom.
- Include `validation_flags: list[ValidationFlag]` on each atom, where `ValidationFlag` carries a `reason` string and `severity` enum.
- Define a `CIRDocument` wrapper: list of `RateAtom` plus document-level metadata (source file, extraction timestamp, carrier config name used, overall confidence score).
- Pathway FYP/TY2P commission rates are confirmed to map to the existing Attained/Issue Age (FYP → Issue_Age) and Age-Duration (TY2P → Age_Duration) schemas with no additional fields. The commission type and option code are encoded in the Rate ID itself (e.g., `B0805IB07B`), not as separate columns. No `commission_type` or `option` field is needed on `RateAtom`.

**Patterns to follow:**
- LAI-866 Bedrock Pydantic model pattern: Pydantic v2 models with `model_validate()`, avoid mutable defaults.
- `output format/` sample LifePRO CSV templates as the authoritative column reference.

**Test scenarios:**
- Happy path: construct a `CIRDocument` with Age-Duration atoms from known ref-project output; serialize and deserialize; assert field round-trip fidelity.
- Happy path: construct a Declared Interest document with FYP commission type; assert `investment_code` and multiplier fields are populated without error.
- Edge case: `RateAtom` with null `provenance_id` serializes without error.
- Edge case: `RateAtom` with an empty `validation_flags` list serializes correctly.
- Error path: constructing a `RateAtom` with a missing required field raises a `ValidationError`, not a silent null.

**Verification:**
- All three LifePRO output types can be represented as valid `CIRDocument` instances.
- Pathway FYP/TY2P commission axes are representable without schema extension.
- `provenance_id` nullable field exists on `RateAtom`.

---

- [ ] **Unit 2: PDF Parser Extension — Bbox Capture and Multi-Page Table Stitching**

**Goal:** Extend `pdf_parser.py` to (a) capture per-cell bounding box coordinates and page numbers in parser output, and (b) stitch multi-page tables using the existing `previous_table_id`/`next_table_id` chain. This unblocks Provenance Sidecar (Unit 4) and Rate Table source tracing (R14).

**Requirements:** R14, R15

**Dependencies:** None (extends existing file)

**Files:**
- Modify: `backend/src/parser/pdf_parser.py` (copy of root-level `pdf_parser.py` into the new directory structure; root version preserved as reference)
- Test: `backend/tests/test_parser.py`

**Approach:**
- In `_parse_table()`, add `"bbox": cell.get("bounding box")` and `"page": cell.get("page number")` to each cell's output dict. The raw opendataloader-pdf JSON already contains these fields at every level; they are currently discarded.
- Add a `stitch_tables(tables: list[dict]) -> list[dict]` function that walks the `next_table_id` chain, merges continuation tables into the root table, and deduplicates repeated header rows. The `previous_table_id` / `next_table_id` fields are already captured in existing parser output.
- Preserve all existing output fields; this is a pure addition, not a replacement.
- Add a `bbox_mode: bool = True` parameter to the main parse function so callers can opt out of bbox capture if memory is a concern for very large documents.

**Patterns to follow:**
- Existing `_parse_table()` structure in `pdf_parser.py`; match the return dict shape and add new keys.

**Test scenarios:**
- Happy path: parse `output/Navigator 1 2 3 Rate Card 5.3.25.json` (single-page); assert every cell dict contains `"bbox"` as a list of 4 floats and `"page"` as an int.
- Happy path: parse a multi-page table JSON fixture where `next_table_id` is set; assert stitched output is a single table with deduplicated headers.
- Edge case: cell with no `"bounding box"` key in raw JSON produces `"bbox": None` in output without raising an exception.
- Edge case: `stitch_tables` with no `next_table_id` entries returns the original list unchanged.
- Error path: malformed raw JSON (missing `kids` key) does not cause an unhandled exception; returns partial output with a warning log.

**Verification:**
- Parsing `Navigator 1 2 3 Rate Card 5.3.25.pdf` in hybrid mode produces cell dicts with non-null `bbox` and `page` fields.
- Multi-page tables in the 496-page sample appear as a single stitched table in the output.
- All existing tests in the notebook pass unchanged.

---

- [ ] **Unit 3: Carrier YAML Config Engine**

**Goal:** Replace hardcoded per-processor constants (gender, band, UW class, sheet names, row offsets, duration rules) with a per-carrier YAML config file and a Python engine that reads any config. New carriers become config files, not code deploys.

**Requirements:** R6 (carrier config cited in Extraction Plan), R21 (write-back requires config files to exist)

**Dependencies:** None

**Files:**
- Create: `backend/src/config/engine.py`
- Create: `backend/src/config/lock.py`
- Create: `backend/src/config/carriers/` (directory; initial files for the two known carriers from ref projects)
- Test: `backend/tests/test_config.py`

**Approach:**
- YAML schema must cover: sheet name patterns (regex or literal), header row offset, column-role assignments (column index → field name), gender/band/UW class constant mappings, duration rule (one of `first_duration_zero`, `forward_fill`, `last_duration_repeat`), rate type, composite plan-code builder rules, Select & Ultimate rate flag, and effective date derivation rule.
- `engine.py` exposes a `CarrierConfig.load(carrier_name: str) -> CarrierConfig` factory and a `CarrierConfig.resolve_column(col_index: int) -> str` resolver. The engine reads YAML, validates against a Pydantic schema, and caches loaded configs in-process.
- `lock.py` implements an advisory file lock (e.g., `fcntl.flock` on Linux / `msvcrt.locking` on Windows) for write-back operations (R21). Lock is acquired before writing, released after. If the lock cannot be acquired within a timeout, the write is queued and retried once.
- Start by encoding the two ref-project processors (CFO, AttainedAge) as YAML files. Use these as the schema design checklist.
- Pathway-specific axes (FYP/TY2P, commission options A/B/C/D) should be representable in the schema but do not need test carriers in v1.

**Patterns to follow:**
- Existing processor classes in `ref projects/exl-genai-productconfig-rate-extraction/` as the ground truth for what constants need YAML representation.

**Test scenarios:**
- Happy path: load a carrier YAML for the CFO processor; assert `resolve_column(3)` returns the correct field name.
- Happy path: load a carrier YAML for the AttainedAge processor; assert gender/band/UW class constant mappings match the hardcoded values in the existing processor.
- Edge case: YAML file missing a required field raises a `ValidationError` with the field name in the message.
- Edge case: two threads calling `write_back(carrier, key, value)` simultaneously; assert one write succeeds and the other does not produce data corruption (file lock prevents interleave).
- Error path: carrier name not found in `carriers/` directory raises a `CarrierNotFoundError` with a helpful message, not a generic `FileNotFoundError`.

**Verification:**
- The CFO and AttainedAge processors can be driven entirely from their YAML configs with no hardcoded constants.
- `CarrierConfig.load()` raises a clear error for unknown carriers.
- `lock.py` prevents concurrent write corruption in a two-thread test.

---

- [ ] **Unit 4: Provenance Sidecar**

**Goal:** Build the per-rate-atom provenance record layer. For each `RateAtom` produced by extraction, generate a `ProvenanceRecord` linking the atom to its exact source location: PDF (page, bbox) or Excel (sheet, cell reference, surrounding range). Store sidecar records alongside the CIR document so the frontend can retrieve them by `provenance_id`.

**Requirements:** R13, R14, R15

**Dependencies:** Unit 1 (CIR `provenance_id` field), Unit 2 (parser bbox output)

**Files:**
- Create: `backend/src/provenance/sidecar.py`
- Test: `backend/tests/test_provenance.py`

**Approach:**
- `ProvenanceRecord` Pydantic model: `id: str`, `source_type: Literal["pdf", "excel"]`, `source_file: str`, `confidence: float`, PDF fields (`page: int | None`, `bbox: list[float] | None`), Excel fields (`sheet: str | None`, `cell_ref: str | None`, `surrounding_range: list[list[Any]] | None`).
- `surrounding_range` for Excel covers ±2 rows and ±2 columns around the source cell by default.
- `ProvenanceSidecar` is a dict keyed by `provenance_id` (UUID string). Built during extraction alongside the CIR document; stored in agent state so the frontend's `useFrontendTool "requestSourcePreview"` call can look up a record by ID.
- When the parser produces a cell with `bbox: None`, the sidecar record for that atom is created with `bbox: None`; the frontend renders the graceful degradation message (Key Technical Decisions).

**Patterns to follow:**
- CIR schema Pydantic patterns from Unit 1.

**Test scenarios:**
- Happy path: given a parsed PDF table cell with valid bbox and page, build a `ProvenanceRecord` with all PDF fields populated.
- Happy path: given an Excel cell reference with a mock surrounding range, build a `ProvenanceRecord` with all Excel fields populated and `surrounding_range` of shape (5×5) for ±2 range.
- Edge case: cell with `bbox: None` produces a valid `ProvenanceRecord` with `bbox: None` and `page: None`; no exception raised.
- Edge case: surrounding range request at the edge of a sheet (row 0, col 0) clamps to available rows/cols without raising an index error.
- Integration: build a `ProvenanceSidecar` from a full parsed PDF document; assert every `RateAtom` in the corresponding CIR document has a matching `provenance_id` key in the sidecar.

**Verification:**
- Every `RateAtom` in a test CIR document has a corresponding `ProvenanceRecord` in the sidecar.
- `ProvenanceRecord` for a PDF cell with missing bbox does not raise an error.
- `requestSourcePreview` lookup by `provenance_id` returns the correct record in < 5ms for a 500-row rate table.

---

### Phase 2: Backend Agent (FastAPI + LangGraph)

---

- [ ] **Unit 5: Agent Skeleton — FastAPI, LangGraph Graph, AG-UI Endpoint**

**Goal:** Establish the FastAPI server with the LangGraph agent graph wired to CopilotKit via the AG-UI protocol. Define `AgentState`, the full node topology, and the entry/exit structure. No business logic in nodes yet — each node is a stub returning `{"phase": "..."}` state updates.

**Requirements:** R22 (progress state emitted from every node stub)

**Dependencies:** None (no Phase 1 prerequisites needed for skeleton)

**Files:**
- Create: `backend/main.py`
- Create: `backend/src/agent/state.py`
- Create: `backend/src/agent/graph.py`
- Create: `backend/src/agent/nodes/ingest.py` (stub)
- Create: `backend/src/agent/nodes/plan.py` (stub)
- Create: `backend/src/agent/nodes/extract.py` (stub)
- Create: `backend/src/agent/nodes/export.py` (stub)
- Create: `backend/pyproject.toml`
- Test: `backend/tests/test_agent_graph.py`

**Approach:**
- `AgentState` extends `CopilotKitState` and adds: `phase: str`, `s3_key: str | None`, `parsed_doc: dict | None`, `extraction_plan: dict | None`, `cir_document: dict | None`, `sidecar: dict | None`, `validation_result: dict | None`, `output_s3_key: str | None`, `download_url: str | None`, `correction_count: int` (for the 10-iteration cap), `error: str | None`.
- Graph topology: `START → ingest → plan_generation → [clarifying_questions? →] plan_confirmation_hitl → extraction → approval_hitl → export → END`. Use `Command` with conditional routing for the correction loop (`plan_generation` ↔ `plan_confirmation_hitl`) and the 10-iteration cap exit to a `start_over` terminal node.
- `MemorySaver` checkpointer for session persistence within a conversation thread.
- `add_langgraph_fastapi_endpoint` from `ag-ui-langgraph` exposes the graph at `POST /`.
- All nodes emit `copilotkit_emit_state(config, {"phase": node_name})` as their first action.

**Execution note:** Implement node stubs with phase-only state emissions and verify the full graph compiles and the AG-UI endpoint responds before adding business logic.

**Patterns to follow:**
- `skills/copilotkit/skills/copilotkit-integrations/references/integrations/langgraph.md` — `LangGraphAGUIAgent` + `add_langgraph_fastapi_endpoint` pattern.
- `skills/langgraph-fundamentals/` — `CopilotKitState`, `StateGraph`, `Command`, `MemorySaver`.

**Test scenarios:**
- Happy path: compile the graph with `MemorySaver`; assert no `ValueError` (missing edges, unreachable nodes).
- Happy path: invoke the compiled graph with a stub input `{"phase": "idle"}`; assert the graph runs to END without error.
- Happy path: `main.py` FastAPI app starts without import errors; `GET /health` returns 200 (add a health check route).
- Integration: `POST /` with a valid `RunAgentInput` body returns an SSE stream starting with a `RUN_STARTED` event.

**Verification:**
- `python -c "from src.agent.graph import graph; print(graph.get_graph().to_json())"` prints a valid graph JSON with all expected nodes.
- FastAPI server starts on port 8123.
- AG-UI endpoint returns SSE events for a stub run.

---

- [ ] **Unit 6: Document Ingestion Flow — Presigned Upload, Parse Trigger, Progress**

**Goal:** Implement the full document ingestion path: frontend requests a presigned PUT URL, uploads directly to S3, backend is notified, async parsing begins, progress is streamed to the frontend. Satisfies R1–R3 and R22 for the ingestion phase.

**Requirements:** R1, R2, R3, R22

**Dependencies:** Unit 2 (extended PDF parser), Unit 5 (agent skeleton)

**Files:**
- Create: `backend/src/agent/tools/s3.py`
- Modify: `backend/src/agent/nodes/ingest.py`
- Test: `backend/tests/test_agent_graph.py` (extend)

**Approach:**
- `s3.py` exposes: `generate_presigned_put_url(filename, content_type) -> (url, s3_key)` (uses `boto3.client("s3").generate_presigned_url("put_object", ExpiresIn=300)`), `verify_upload(s3_key)` (uses `head_object`), and `generate_presigned_get_url(s3_key, ttl_seconds=86400) -> str`.
- Input bucket name from `INPUT_BUCKET` env var; output bucket from `OUTPUT_BUCKET` env var (consistent with existing Lambda convention).
- The presigned PUT URL endpoint (`POST /upload-url`) and upload-complete notification endpoint (`POST /upload-complete`) are FastAPI routes in `main.py`, separate from the AG-UI agent endpoint. The upload-complete handler verifies the object exists and then triggers the LangGraph graph run via the checkpointer thread.
- `ingest_node` receives the verified `s3_key`, downloads the file, routes to the extended PDF parser (Unit 2) or MCP Excel tool based on file extension, and emits `copilotkit_emit_state` progress updates at parse start and parse complete.
- Use `RetryPolicy(max_attempts=3)` on the ingest node for transient S3 failures.
- For Excel files: the MCP Excel tool integration is a placeholder in v1 (stub returning raw sheet data); full MCP Streamable HTTP connection is an infrastructure decision deferred to implementation.

**Patterns to follow:**
- `ref projects/exl-genai-productconfig-rate-extraction/lambda_function.py` — `boto3.client("s3")`, `get_object`, `put_object`, `OUTPUT_BUCKET` env var pattern.
- `skills/langgraph-fundamentals/` — `RetryPolicy`.

**Test scenarios:**
- Happy path: `generate_presigned_put_url("test.pdf", "application/pdf")` returns a URL string starting with `https://` and an S3 key containing a UUID.
- Happy path: `verify_upload(s3_key)` returns `True` when the object exists (mock S3 with `moto`).
- Edge case: `verify_upload` raises `FileNotFoundError` (not a generic boto3 exception) when the object does not exist.
- Error path: `ingest_node` with a non-existent S3 key sets `state.error` and `state.phase = "error"` without raising an unhandled exception.
- Integration: full ingest node run with a real PDF file in `output/` produces non-null `parsed_doc` in agent state with cells containing `"bbox"` keys.

**Verification:**
- Presigned PUT URL is generated successfully for a test filename.
- Parsing the Navigator PDF via the ingest node populates `state.parsed_doc` with bbox data.
- `state.phase` transitions from `"idle"` → `"parsing"` → `"plan_ready"` during a test run.

---

- [ ] **Unit 7: Plan Generation Nodes — Summary Card, Extraction Plan, Clarifying Questions**

**Goal:** Implement the nodes that produce the Summary Card data (R4), the Extraction Plan (R6), and the batch clarifying question flow (R9). The HITL plan confirmation gate is part of this unit.

**Requirements:** R4, R5, R6, R7, R8, R9, R22

**Dependencies:** Unit 3 (Carrier YAML for config lookup), Unit 5 (agent skeleton), Unit 6 (parsed_doc in state)

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`
- Test: `backend/tests/test_agent_graph.py` (extend)

**Approach:**
- `plan_generation_node` reads `state.parsed_doc`, uses the Carrier YAML engine to match carrier config (or falls back to LLM-assisted mapping for unknown carriers), computes confidence score (aggregate of table-level detection scores, 0–100), and builds `ExtractionPlanData`: list of per-table mappings with rate type, carrier config name, and column assignments.
- If any table has unresolvable mappings (no carrier match and no LLM confidence), collect all unknowns and emit them as a single `useFrontendTool "askClarifyingQuestions"` call with a structured question batch. Wait for `respond()` before building the final plan.
- After the full plan is ready, emit it via `useFrontendTool "renderExtractionPlan"` (rendered by `useRenderToolCall` on the frontend).
- `plan_confirmation_hitl_node` calls `copilotkit_interrupt(action="confirmExtractionPlan", args={"plan": ...})`. The `useHumanInTheLoop` hook on the frontend renders the confirmation UI. If the actuary provides corrections, the response includes the correction text; the node increments `state.correction_count` and routes back to `plan_generation_node` via `Command`. If `correction_count >= 10`, route to `start_over_node` instead.
- Confidence score computation: average the `confidence` fields from each table element in the opendataloader-pdf JSON output. If opendataloader-pdf does not provide a confidence field directly, use the ratio of successfully mapped columns to total columns as a proxy.

**Patterns to follow:**
- Brainstorming session Arch #3: batch clarifying questions as a structured question block.
- `skills/copilotkit/skills/copilotkit-develop/SKILL.md` — `useHumanInTheLoop` HITL pattern.

**Test scenarios:**
- Happy path: `plan_generation_node` with a known carrier YAML produces a complete `ExtractionPlanData` with no unknowns; `clarifying_questions` step is skipped.
- Happy path: plan confirmation HITL responds with "confirmed"; `correction_count` remains 0; graph proceeds to extraction.
- Edge case: actuary provides corrections 9 times; on the 10th iteration `correction_count >= 10`; graph routes to `start_over_node` and emits a "start over" message in chat.
- Edge case: document with 3 tables, 2 of which have unknown mappings; both unknowns are surfaced in a single clarifying question batch, not two sequential waits.
- Error path: carrier YAML engine raises `CarrierNotFoundError`; plan generation falls back to LLM-only mapping and includes a warning in the Summary Card.

**Verification:**
- Summary Card data (confidence score, table count, rate types detected) is present in agent state after `plan_generation_node` runs.
- HITL plan confirmation blocks the graph until `respond()` is called.
- Correction loop exits at 10 iterations with a start-over message.

---

- [ ] **Unit 8: Extraction, CIR Build, and Validation Node**

**Goal:** Implement the extraction node that takes the confirmed Extraction Plan, produces a `CIRDocument`, runs validation, and emits the Rate Table data. Satisfies R10–R12.

**Requirements:** R10, R11, R12, R20, R22

**Dependencies:** Unit 1 (CIR schema), Unit 3 (Carrier YAML), Unit 4 (Provenance Sidecar), Unit 7 (confirmed extraction plan in state)

**Files:**
- Modify: `backend/src/agent/nodes/extract.py`
- Create: `backend/src/validation/rules.py`
- Test: `backend/tests/test_agent_graph.py` (extend)

**Approach:**
- `extraction_node` iterates over the confirmed Extraction Plan table by table, applies the Carrier YAML config to produce `RateAtom` instances, and simultaneously builds `ProvenanceRecord` entries from the parsed cell bbox data.
- If an unknown mapping is encountered mid-extraction (R20), the node emits a `useFrontendTool "askMidExtractionQuestion"` call, waits for the answer, writes the answer back to the carrier YAML via `CarrierConfig.write_back()` (with file lock), and **restarts extraction from the beginning** (re-invokes the extraction loop with the updated config). State `correction_count` is not incremented for mid-extraction stops (they are distinct from plan corrections).
- `validation/rules.py` defines basic LifePRO column conformance checks: required fields present, rate value is a float > 0, `rate_type` is one of the three known values, `band` matches known values per carrier config. Flagged atoms include `reason` strings.
- After extraction and validation, emit `copilotkit_emit_state({"phase": "review_ready", "cir_document": ..., "validation_result": ...})` and call `useFrontendTool "renderRateTable"` with the rate table data and flagged row metadata.

**Patterns to follow:**
- Existing `BaseProcessor.process_dataframe()` pattern from ref projects as a reference for column assignment logic — the new extraction node replaces this with YAML-driven config but the transformation steps are the same.

**Test scenarios:**
- Happy path: extraction node with a known carrier config + confirmed plan produces a `CIRDocument` with all `RateAtom` fields populated and no null required fields.
- Happy path: validation of a clean extraction produces `validation_flags = []` on all atoms; `flagged_count = 0` in the validation summary.
- Edge case: extraction encounters an unknown column mapping at atom #47 of 200; agent stops, actuary provides answer, extraction restarts from atom #1; final CIR has 200 atoms including #47.
- Edge case: all 200 rows fail the rate-value conformance check (e.g., rates extracted as strings); all atoms are flagged with reason "rate value is not a positive float"; `flagged_count = 200`; extraction still completes.
- Integration: extraction node runs end-to-end on the Navigator PDF; produces a `CIRDocument` with a `ProvenanceSidecar`; every `RateAtom.provenance_id` has a matching key in the sidecar.

**Verification:**
- `state.cir_document` is populated after extraction.
- `state.sidecar` contains one record per `RateAtom`.
- `state.phase == "review_ready"` after extraction.
- Rate Table data emitted to the frontend contains flagged row metadata.

---

- [ ] **Unit 9: Export Node — CSV Generation, S3 Output, Download URL**

**Goal:** Implement the export node: approval HITL gate (R16/R19), LifePRO CSV generation from the CIR document, S3 output upload, presigned download URL generation, and download button rendering (R17/R18).

**Requirements:** R16, R17, R18, R19, R22

**Dependencies:** Unit 1 (CIR schema), Unit 6 (S3 tools), Unit 8 (CIR document in state)

**Files:**
- Modify: `backend/src/agent/nodes/export.py`
- Test: `backend/tests/test_agent_graph.py` (extend)

**Approach:**
- `approval_hitl_node` calls `copilotkit_interrupt(action="approveAndExport", args={"flagged_count": ..., "total_rows": ...})`. If `flagged_count > 0`, the frontend renders a confirmation dialog (second HITL step) requiring explicit acknowledgment. The graph waits for `respond("approved")` before proceeding to CSV generation.
- `export_node` serializes the `CIRDocument` to LifePRO CSV format using the schema-appropriate column order (Age-Duration, Attained/Issue Age, or Declared Interest). Column order is fixed per output schema — CSV sort order follows extraction order, not the actuary's display sort order in the Rate Table.
- Upload CSV to S3 output bucket using the existing `put_object` pattern. Output key follows the existing convention: `{OUTPUT_PREFIX}{base_name}_{schema_type}_{timestamp}.csv`.
- Call `generate_presigned_get_url(s3_key, ttl_seconds=86400)` from `s3.py`. Emit `STATE_SNAPSHOT phase=exported` with `download_url` in state. Frontend's `useAgent` picks up `state.download_url` and renders the download button.
- Add a `POST /refresh-download-url` FastAPI route that regenerates the presigned URL for a given `output_s3_key` (for actuary re-access after 24h expiry).

**Patterns to follow:**
- `ref projects/exl-genai-productconfig-rate-extraction/lambda_function.py` — `put_object`, `OUTPUT_BUCKET`, output key convention.

**Test scenarios:**
- Happy path: approval HITL responds "approved" with 0 flagged rows; no confirmation dialog step; export proceeds immediately.
- Happy path: approval HITL responds "approved" with 5 flagged rows; confirmation dialog is presented; actuary acknowledges; export proceeds.
- Happy path: CSV generated from a valid `CIRDocument` has exactly the right columns in the right order for the Age-Duration schema.
- Edge case: approval HITL responds "rejected" (actuary clicks cancel); graph routes back to the `review_ready` state (Rate Table still visible); actuary can continue reviewing or provide chat corrections.
- Error path: `put_object` raises a `ClientError`; `state.error` is set; agent emits an error message in chat with a "Try again" action; `state.phase = "error"`.
- Integration: full export run (approval → CSV generation → S3 upload → presigned URL); assert `state.download_url` is a valid HTTPS URL containing the output bucket name.

**Verification:**
- `state.phase == "exported"` and `state.download_url` is populated after successful export.
- CSV column order matches LifePRO template for the rate type used.
- Rejection routes back to Rate Table review without losing `state.cir_document`.

---

### Phase 3: Next.js Frontend

---

- [x] **Unit 10: Next.js Scaffold and CopilotKit Runtime Wiring**

**Goal:** Create the Next.js App Router project, install CopilotKit v2 packages, wire up the `CopilotRuntime` API route with `LangGraphHttpAgent`, and wrap the app with `CopilotKitProvider`. Renders a bare `CopilotChat` connected to the agent.

**Requirements:** R5 (CopilotKit renders components), R22 (progress visible in chat)

**Dependencies:** Unit 5 (FastAPI agent running on port 8123)

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/src/app/layout.tsx`
- Create: `frontend/src/app/page.tsx`
- Create: `frontend/src/app/api/copilotkit/route.ts`

**Approach:**
- Install: `@copilotkit/react`, `@copilotkit/runtime`, plus Next.js, TypeScript, Tailwind CSS.
- `route.ts` creates `CopilotRuntime` with `LangGraphHttpAgent({ url: process.env.AGENT_URL || "http://localhost:8123" })` and uses `copilotRuntimeNextJSAppRouterEndpoint` with `ExperimentalEmptyAdapter`.
- `layout.tsx` wraps children in `CopilotKitProvider` with `runtimeUrl="/api/copilotkit"` and `agent="rate_extraction_agent"`.
- `page.tsx` renders `<CopilotChat />` as the sole content.
- `AGENT_URL` env var for backend URL; `NEXT_PUBLIC_APP_URL` for frontend origin (needed for S3 CORS config).

**Test expectation: none** — this unit is scaffold and wiring; correctness is verified by a running chat session, not unit tests.

**Verification:**
- `npm run dev` starts without errors.
- Browser at `localhost:3000` shows the CopilotKit chat UI.
- Sending a message reaches the LangGraph agent and a response appears in chat.

---

- [x] **Unit 11: File Upload Component and Presigned PUT Flow**

**Goal:** Implement the `FileUpload` React component that accepts PDF or Excel files, requests a presigned PUT URL from the backend, uploads directly to S3, and notifies the backend to trigger the agent run. Upload control is disabled after the first file is accepted for the session.

**Requirements:** R1, R2, R3, R22

**Dependencies:** Unit 6 (presigned PUT endpoints), Unit 10 (Next.js scaffold)

**Files:**
- Create: `frontend/src/components/FileUpload.tsx`
- Modify: `frontend/src/app/page.tsx` (embed FileUpload in the chat page)
- Create: `frontend/src/app/api/upload-url/route.ts` (Next.js proxy to backend)
- Create: `frontend/src/app/api/upload-complete/route.ts` (Next.js proxy to backend)

**Approach:**
- `FileUpload` accepts `application/pdf`, `.xlsx`, `.xls` MIME types via a `<input type="file" accept="...">` and drag-and-drop. Displays filename and progress bar during upload.
- On file selection: POST to `/api/upload-url` → PUT to the returned presigned URL → POST to `/api/upload-complete` with `s3Key` and the active chat `threadId`.
- After the `upload-complete` response, the `FileUpload` component becomes disabled and shows "Processing [filename]..." state. A second drag-and-drop attempt triggers a toast: "Session already has an active document."
- The Next.js API routes (`/api/upload-url`, `/api/upload-complete`) are lightweight proxies to the FastAPI backend — they add the session `threadId` from the user's cookie/session context.
- The `threadId` ties the S3 upload notification to the correct LangGraph checkpoint so the agent run continues in the right conversation thread.

**Patterns to follow:**
- Standard presigned PUT pattern from external research (researched during planning).

**Test scenarios:**
- Happy path: selecting a PDF file triggers a PUT to a URL matching `https://*.amazonaws.com/`; after completion the upload control shows disabled state.
- Edge case: uploading a `.txt` file is rejected by the file input's `accept` filter before the presigned URL is even requested.
- Edge case: second file drag-and-drop on a session with an active document shows the rejection toast without triggering a new upload.
- Error path: presigned PUT returns a non-2xx status; component shows an error state "Upload failed. Please try again." and re-enables the upload control.

**Verification:**
- A PDF file uploads to S3 and the backend `upload-complete` route responds 200.
- After upload, the FileUpload control is visually disabled.
- The chat UI shows the agent's "parsing" progress message within 3 seconds of upload completion.

---

- [x] **Unit 12: Generative UI Components — SummaryCard, ExtractionPlanCard, RateTable, SourcePreview**

**Goal:** Implement the four interactive React components rendered mid-conversation by `useRenderToolCall`. Each component receives structured data from the agent via tool call arguments and renders the appropriate UI.

**Requirements:** R4, R5, R10, R11, R12, R13, R14, R15

**Dependencies:** Unit 7 (Summary Card and plan data), Unit 8 (Rate Table and validation data), Unit 10 (Next.js scaffold)

**Files:**
- Create: `frontend/src/components/SummaryCard.tsx`
- Create: `frontend/src/components/ExtractionPlanCard.tsx`
- Create: `frontend/src/components/RateTable.tsx`
- Create: `frontend/src/components/SourcePreview.tsx`
- Create: `frontend/src/hooks/useRateSession.ts`

**Approach:**
- `useRateSession.ts` wraps `useAgent<AgentState>({ name: "rate_extraction_agent" })` and exposes `phase`, `validationResult`, and `downloadUrl` to consuming components. Single source of truth for session phase; no local React state for phase transitions.
- `SummaryCard`: displays doc name, table count, rate types per table, confidence score as a three-tier label (High/Medium/Low with color). Rendered via `useRenderToolCall({ name: "renderSummaryCard" })`.
- `ExtractionPlanCard`: displays per-table plan (rate type, carrier config, column mappings). Rendered via `useRenderToolCall({ name: "renderExtractionPlan" })`. Displayed alongside the HITL confirmation UI (Unit 13).
- `RateTable`: sortable table using a headless table library (e.g., TanStack Table). Flagged rows have a red left border. Each cell is clickable — click triggers `useFrontendTool "requestSourcePreview"` with the `provenance_id`. Includes the Approve and Export button. Rendered via `useRenderToolCall({ name: "renderRateTable" })`.
- `SourcePreview`: displays PDF provenance (file name, page, bbox coords) or Excel provenance (file name, sheet, cell reference, mini-table grid with highlighted cell). Renders "Source reference unavailable for this cell" when `bbox` and `cell_ref` are both null. Rendered via `useRenderToolCall({ name: "renderSourcePreview" })`.
- Sort state in `RateTable` is display-only; it does not affect the CSV export order (which follows extraction order).

**Patterns to follow:**
- `skills/copilotkit/skills/copilotkit-develop/SKILL.md` — `useRenderToolCall`, `useFrontendTool` patterns.

**Test scenarios:**
- Happy path: `SummaryCard` with confidence score 82 renders "High" label with green color indicator.
- Happy path: `SummaryCard` with confidence score 55 renders "Low" label with a warning indicator.
- Happy path: `RateTable` with 3 flagged rows renders those rows with a red left border; unflagged rows have no border indicator.
- Happy path: clicking a cell with a valid `provenance_id` calls `requestSourcePreview` with that ID.
- Edge case: `SourcePreview` with `bbox: null` and `cell_ref: null` renders "Source reference unavailable for this cell" without a React error.
- Edge case: `RateTable` with 500 rows sorts by the "Age" column without noticeable jank (no full re-render of entire list on sort).
- Edge case: `ExtractionPlanCard` with a table that has an unknown mapping renders a "Clarification needed" badge on that table row.

**Verification:**
- All four components render without console errors on the full happy-path data fixtures.
- Flagged rows are visually distinct from unflagged rows in `RateTable`.
- Source preview with missing provenance renders the graceful degradation message.

---

- [x] **Unit 13: HITL Hooks, Approval Flow, Progress States, and Error States**

**Goal:** Wire up all `useHumanInTheLoop` HITL actions (plan confirmation, approval with flagged-row acknowledgment) and `useInterrupt` for mid-extraction questions. Add progress indicators (R22) and error state rendering.

**Requirements:** R7, R16, R19, R20, R22

**Dependencies:** Unit 12 (components), Unit 7 (plan confirmation HITL), Unit 9 (approval HITL), Unit 10 (scaffold)

**Files:**
- Create: `frontend/src/hooks/useAgentActions.ts`
- Modify: `frontend/src/app/page.tsx` (register hooks at page level)

**Approach:**
- `useAgentActions.ts` registers all agent-interactive hooks: `useHumanInTheLoop("confirmExtractionPlan")`, `useHumanInTheLoop("approveAndExport")`, `useFrontendTool("requestSourcePreview")`, `useFrontendTool("askClarifyingQuestions")`, `useFrontendTool("askMidExtractionQuestion")`.
- Plan confirmation HITL renders `ExtractionPlanCard` with Confirm / Provide Corrections buttons. Corrections are entered via a text input; `respond(correctionText)` is called.
- Approval HITL: if `flagged_count > 0`, renders a warning overlay on the Rate Table ("This table has N flagged rows. Approving will export all rows including flagged ones. Proceed?") with Approve / Cancel buttons.
- Progress states: `useRateSession.ts` exposes `phase`; the chat page renders a `ProgressBar` component with descriptive labels for phases `parsing` / `plan_generating` / `extracting` / `exporting`. The bar is only visible when `running === true` from `useAgent`.
- Error state: when `state.phase === "error"` and `state.error` is set, render an error banner in the chat area with the error message and a "Try again" button that re-invokes the last failed step.
- All hooks are registered unconditionally at the page level (not inside conditionals) — CopilotKit v2 requirement.

**Patterns to follow:**
- `skills/copilotkit/skills/copilotkit-develop/SKILL.md` — `useHumanInTheLoop`, `useInterrupt`, `useFrontendTool` patterns. Hook registration must be unconditional.

**Test scenarios:**
- Happy path: plan confirmation HITL renders with Confirm and Corrections buttons when phase is `plan_ready`.
- Happy path: approval HITL with `flagged_count = 0` renders a simple "Approve and Export" button without a warning overlay.
- Happy path: approval HITL with `flagged_count = 5` renders the warning overlay; Approve button calls `respond("approved")`.
- Edge case: mid-extraction question arrives; `useFrontendTool "askMidExtractionQuestion"` renders inline in chat; actuary answer is sent and extraction restarts.
- Edge case: `state.phase === "error"` with a non-null `state.error`; error banner renders with the error text and "Try again" button.
- Edge case: progress bar is not visible when `running === false`.

**Verification:**
- Plan confirmation HITL blocks the agent until Confirm is clicked.
- Approval with flagged rows requires an explicit second confirmation.
- Progress bar appears during `parsing`, `extracting`, and `exporting` phases.
- Error banner renders when `state.phase === "error"`.

---

### Phase 4: Integration

---

- [ ] **Unit 14: End-to-End Integration and Environment Configuration**

**Goal:** Run the full happy path (upload → parse → plan → extract → approve → export) end-to-end in a local Linux container environment. Configure environment variables, Docker Compose for local dev, and document the startup sequence.

**Requirements:** All (integration verification)

**Dependencies:** All prior units

**Files:**
- Create: `docker-compose.yml`
- Create: `backend/.env.example`
- Create: `frontend/.env.local.example`

**Approach:**
- `docker-compose.yml` defines three services: `backend` (FastAPI on port 8123), `frontend` (Next.js on port 3000), and `opendataloader-pdf` (hybrid mode Java service on port 5002). All run on Linux containers — required for `signal.SIGALRM` compatibility.
- S3 bucket CORS policy must permit PUT from `http://localhost:3000` for local dev.
- `backend/.env.example` covers: `INPUT_BUCKET`, `OUTPUT_BUCKET`, `OUTPUT_PREFIX`, `BEDROCK_MODEL_ID`, `AWS_PROFILE` (IAM role profile name), `PDF_PARSER_URL` (opendataloader-pdf port 5002 endpoint). No `OPENAI_API_KEY` — credentials come from the IAM role.
- `frontend/.env.local.example` covers: `AGENT_URL`, `NEXT_PUBLIC_APP_URL`.
- Verify the correction loop (3 cycles → final confirmation) and mid-extraction stop (answer → restart → complete) in a real session with the Navigator PDF.

**Test expectation: none** — integration correctness is verified through live session testing, not automated unit tests. Document pass/fail for each flow in a test log.

**Verification:**
- Full happy path with Navigator PDF completes in < 60 seconds from upload to download URL appearing in chat.
- Correction loop (3 cycles) terminates correctly and produces a valid extraction.
- Mid-extraction stop (inject an unknown column manually via config edit) triggers a question in chat, restart occurs after answer, export succeeds.
- `state.download_url` presigned URL downloads a valid LifePRO CSV when opened in a browser.

---

## System-Wide Impact

- **Interaction graph:** The LangGraph agent holds the primary session state (`AgentState` via `MemorySaver`). Frontend `useAgent` state is a read-only projection of the backend's `STATE_SNAPSHOT` emissions. The only frontend-to-backend writes are HITL `respond()` calls and `useFrontendTool` handler results. The existing Lambda processors are callable as tools from the extraction node but are not required — the new YAML-driven extraction replaces them for carriers with YAML configs.
- **Error propagation:** All node failures set `state.error` and `state.phase = "error"` rather than raising unhandled exceptions. `RetryPolicy(max_attempts=3)` on ingestion and export nodes handles transient S3 failures before surfacing an error to the actuary. Agent-layer errors are plain-text messages in chat; they do not expose stack traces.
- **State lifecycle risks:** The 10-iteration correction loop cap prevents unbounded state growth. Presigned PUT URL TTL is 5 minutes — if the actuary takes longer to click upload, they must re-request a URL. The `MemorySaver` checkpointer holds session state in-process; server restart loses in-progress sessions (v1 accepted trade-off).
- **API surface parity:** The `POST /upload-url` and `POST /upload-complete` FastAPI routes are new surfaces not covered by the existing Lambda event schema. They must have their own IAM roles and CORS policies independent of the existing Lambda.
- **Integration coverage:** The Source Preview flow (click cell → `useFrontendTool` → sidecar lookup → render) is a cross-layer interaction that unit tests of individual components cannot prove. End-to-end session testing (Unit 14) is required to verify the `provenance_id` chain from PDF parse through CIR to the frontend click handler.
- **Unchanged invariants:** The existing Lambda processors in `ref projects/` are not modified by this plan. The new agent may call them as tools for known-format carriers, but their internal logic is unchanged. The `OUTPUT_BUCKET` / `OUTPUT_PREFIX` convention is preserved for all CSV outputs.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| opendataloader-pdf hybrid mode requires a persistent Java sidecar — not compatible with Lambda-style ephemeral deployment | Plan the Java service as a dedicated Docker container in the deployment topology from day one. Do not attempt Lambda wrapping. |
| `signal.SIGALRM` in existing Lambda code makes Windows-local dev/CI impossible | All dev and CI runs in Linux containers. Document this requirement in `docker-compose.yml` setup instructions. |
| ~~CIR schema / Pathway FYP/TY2P axes~~ | **Resolved**: Pathway FYP → Issue_Age schema; TY2P → Age-Duration schema. Rate ID encodes commission type and option (`B0805IB07B`). No new `RateAtom` fields needed. Unit 1 has no Pathway dependency. |
| MCP Excel server Streamable HTTP transport requires file-system access to uploaded Excel files — conflicts with ephemeral S3 storage | Define S3-to-local mount strategy before Excel integration sprint. In v1, Excel files can be downloaded to ephemeral container storage before MCP tool call. |
| Re-extraction times > 60 seconds may cause actuary abandonment | Monitor extraction time per carrier in early use. Row-level correction (v2) is the unlock if abandonment rates are high. |
| Carrier YAML schema may not cover all known carrier layouts without becoming a mini-language | Encode the two ref-project carriers in YAML first; validate schema expressiveness before generalizing. |
| Presigned URL 24h TTL may expire before an actuary returns to a chat transcript | `POST /refresh-download-url` regenerates the URL on demand. The download button should indicate expiry state and offer a refresh action. |
| `MemorySaver` checkpointer loses session state on server restart | v1 accepted trade-off. Document: if the backend restarts mid-session, the actuary must re-upload. v2 enhancement: persistent checkpointer (e.g., Redis or DynamoDB). |
| Concurrent YAML write-back conflicts | File-level advisory lock (Unit 3). Concurrent write conflicts are logged. No merge strategy in v1. |
| Authentication is out of scope but the chat interface will expose S3 bucket names and presigned URLs in the frontend | Do not expose bucket names in frontend responses. Return only presigned URLs. Ensure presigned URLs use separate IAM credentials scoped to `s3:GetObject` on the output bucket only. |

## Documentation / Operational Notes

- opendataloader-pdf hybrid mode (port 5002) must be running before any PDF parsing. Health check the PDF service on backend startup.
- S3 CORS policy must permit `PUT` from the frontend origin (localhost:3000 for dev; production domain for prod) before file upload works.
- `INPUT_BUCKET` and `OUTPUT_BUCKET` must be separate S3 buckets with separate IAM roles: `s3:PutObject` on input (frontend IAM for presigned PUT), `s3:GetObject` on input + `s3:PutObject` on output (backend IAM).
- The correction loop cap (10 iterations) and re-extraction-on-stop behavior should be communicated to actuaries in a brief onboarding note to set expectations.

## Sources & References

- **Origin document:** [docs/brainstorms/2026-04-21-generative-ui-chat-interface-requirements.md](docs/brainstorms/2026-04-21-generative-ui-chat-interface-requirements.md)
- **Ideation doc:** [docs/ideation/2026-04-21-rate-extraction-pipeline-ideation.md](docs/ideation/2026-04-21-rate-extraction-pipeline-ideation.md)
- **Brainstorming session:** [_bmad-output/brainstorming/brainstorming-session-2026-04-15-001.md](_bmad-output/brainstorming/brainstorming-session-2026-04-15-001.md)
- **Reference Lambda:** `ref projects/exl-genai-productconfig-rate-extraction/`
- **CopilotKit v2 skill:** `.claude/skills/copilotkit/skills/copilotkit-develop/SKILL.md`
- **LangGraph integration:** `.claude/skills/copilotkit/skills/copilotkit-integrations/references/integrations/langgraph.md`
- **LangGraph fundamentals:** `.claude/skills/langgraph-fundamentals/`
- **Related Jira:** LAI-866 (DynamoDB job-status pattern, SIGALRM issue)
