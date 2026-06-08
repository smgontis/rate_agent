---
date: 2026-04-21
topic: rate-extraction-pipeline
focus: open-ended codebase ideation
mode: repo-grounded
---

# Ideation: Insurance Rate Extraction Pipeline

## Grounding Context

**Project shape:** Python + Java (opendataloader-pdf) pipeline that parses insurance rate card PDFs and Excel files and transforms extracted rate tables into LifePRO upload CSVs. Three output schemas: Age-Duration, Attained/Issue Age, Declared Interest Rates. Column order is fixed and critical for LifePRO import.

**Notable patterns:** Ref project (AWS Lambda) uses `data_type_identifier.py` pattern-matching classifier + specialized processors per rate type (HVWL_CV, GLWB210/320, CFO, AttainedAge). Each processor contains hardcoded constants for gender, band, UW class, sheet names, row offsets.

**Pain points:** Every new carrier = developer code change. Silent mapping errors. No output validation. No user-facing interface. PDF table splitting across pages unhandled. No provenance/traceability.

**Architecture direction:** Agent-driven, config-first (YAML per carrier), LLM handles unknown formats via clarification Q&A, MCP tool layer for Excel + PDF access.

**Library:** opendataloader-pdf — local mode (0.489 table TEDS), hybrid mode (0.928 TEDS). Outputs JSON with per-element type, page number, bounding box, content, previous_table_id/next_table_id chain.

## Ranked Ideas

### 1. Canonical Intermediate Representation (CIR)
**Description:** Normalized "rate atom" JSON schema that every source format (PDF/Excel/carrier) is coerced into before any LifePRO CSV rendering. Front-half: carrier-specific YAML config → CIR producer. Back-half: shared, carrier-blind schema renderer.
**Rationale:** Core architectural unlock. Decouples carrier-specific parsing from output formatting. Every other idea (validation, provenance, UI) builds on this contract.
**Downsides:** Requires careful upfront schema design to cover all 3 LifePRO output types and all known carrier axis variations.
**Confidence:** 92%
**Complexity:** Medium
**Status:** Unexplored

### 2. Config-First Carrier YAML with Dynamic Constant Resolution
**Description:** Replace all hardcoded constants (Gender, Band, UW Class, sheet names, row offsets, duration start) with per-carrier YAML files. Constants become queries against the source document. One Python engine reads any config.
**Rationale:** Directly kills the #1 pain — new carrier onboarding becomes a config file, not a code deploy.
**Downsides:** YAML schema must be expressive enough to cover all known layouts without becoming a mini-language.
**Confidence:** 90%
**Complexity:** Medium
**Status:** Unexplored

### 3. Multi-Page Table Stitching via Linked IDs
**Description:** Walk previous_table_id / next_table_id chain in opendataloader-pdf JSON to reassemble tables split across pages. Deduplicate repeated headers.
**Rationale:** ~20 lines of code. Library already provides the linking data. Closes a whole class of silent partial-table extraction errors.
**Downsides:** Needs verification that next_table_id is reliably populated in hybrid mode.
**Confidence:** 88%
**Complexity:** Low
**Status:** Unexplored

### 4. Human-in-Loop Clarification Q&A with Config Write-Back
**Description:** When the pipeline can't resolve a column role or rate type, surface structured questions to the operator. Answers write back into the carrier YAML — same question never asked twice for that carrier.
**Rationale:** Converts open-ended developer investigation into a bounded, self-terminating Q&A session.
**Downsides:** Question phrasing needs careful design for non-developer operators.
**Confidence:** 86%
**Complexity:** Low
**Status:** Unexplored

### 5. Validation Rule Library with SPC-Calibrated Rate Checks
**Description:** Named, versioned validation rules for LifePRO column conformance + per-product-type rate plausibility. SPC control limits self-calibrate from first successful run. Rules accumulate across carriers.
**Rationale:** Makes silent failures visible. Self-calibrating means no manual range-coding per product. Compounds over time.
**Downsides:** First run for each carrier/product is always uncalibrated.
**Confidence:** 85%
**Complexity:** Medium
**Status:** Unexplored

### 6. Provenance Sidecar (Bounding-Box Linked Lineage)
**Description:** Per-rate-atom provenance record: PDF page + bounding box (or Excel sheet + cell reference), YAML rule applied, normalization step, confidence score. Stored as sidecar JSON alongside each output CSV.
**Rationale:** opendataloader-pdf already provides bounding boxes — this is plumbing. Turns "which page did this come from?" from a manual hunt into a one-click lookup. Data layer for idea #8.
**Downsides:** Storage overhead. No built-in viewer — limited value without the UI layer.
**Confidence:** 82%
**Complexity:** Low–Medium
**Status:** Unexplored

### 7. Extraction Fingerprint Store + Auto-Routing
**Description:** After successful extraction, persist a fingerprint (header hash, bounding box distribution, table count, config used). Auto-route future documents to the right config on high-similarity match; flag near-matches for human review.
**Rationale:** Carrier rate cards update incrementally. Fingerprint store catches "90% similar to last year's card" and routes automatically.
**Downsides:** Similarity matching needs calibration to avoid cross-carrier false positives.
**Confidence:** 80%
**Complexity:** Medium
**Status:** Unexplored

### 8. Generative UI Chat Interface (CopilotKit)
**Description:** A CopilotKit-based chat interface where the extraction agent renders output as interactive UI components mid-conversation — not plain text. Agent calls frontend tools (useFrontendTool) to push rate tables, validation error cards, source cross-reference previews (PDF crop or Excel cell range), and run progress summaries directly into the chat stream. Actuary can ask questions, get visual confirmations, approve/reject extractions, and trigger reruns — all in one window.
**Rationale:** Currently no user interface exists — actuaries get a CSV and hope it's right. This turns the agent into a conversational QA partner. Uses CIR (#1), provenance sidecar (#6), and validation rules (#5) as data layer and surfaces them visually on demand. CopilotKit supports Python backends via LiteLlm/LlmAgent.
**Downsides:** Requires React/Next.js frontend investment. Most complex idea to build. Depends on #1, #5, #6 being in place first to have meaningful data to show.
**Confidence:** 84%
**Complexity:** High
**Status:** Explored — see brainstorm

## Rejection Summary

| # | Idea | Reason Rejected |
|---|------|-----------------|
| 1 | Schema-Targeted Extraction Prompting | Collapsing classify+extract into one prompt loses the CIR intermediate check |
| 2 | Output as Event Stream | Over-engineered for current scale; Lambda+S3 already serves this |
| 3 | Lambda Parallelization | Infrastructure concern, out of scope for pipeline logic layer |
| 4 | LLM as Continuous Streaming Co-Processor | Vague — "streaming annotator" undefined; Human-in-Loop (#4) is the cleaner version |
| 5 | Hub-and-Spoke Schema Routing | Duplicates CIR → schema assignment already implied by YAML config direction |
| 6 | Actuary-Facing Visual Format Builder | Premature UX investment before config format is defined |
| 7 | Narrative Extraction Fallback via LLM | Too niche — only edge cases in Declared Interest rates |
| 8 | Pipeline starts from a Diff | Premature — requires stable extraction baseline first |
| 9 | Simultaneous Classification + Extraction | Loses debuggable step boundary; harder to test and tune |
| 10 | Deterministic Rate ID Generation | One-liner in YAML config; not a standalone idea |
| 11 | Pure Pandas Rule Engine for Excel | Partial scope — subsumed by layered architecture |
| 12 | CloudWatch Observability | Subsumed by validation rule library idea |
