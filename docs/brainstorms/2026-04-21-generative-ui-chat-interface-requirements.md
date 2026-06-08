---
date: 2026-04-21
topic: generative-ui-chat-interface
---

# Generative UI Chat Interface for Insurance Rate Extraction

## Problem Frame

Actuaries receive extracted rate CSVs with no visibility into how the data was produced. Errors surface only after a LifePRO import fails or an analyst catches a wrong rate downstream. There is no user interface to review, question, or approve output before it becomes a problem.

This feature gives actuaries a conversational interface where the extraction agent shows its intent before acting, renders extracted rate tables inline in chat, highlights suspicious rows, and lets the actuary trace any rate back to its exact source cell in the original PDF or Excel. Approval triggers the final CSV export to S3.

## User Flow

The session follows a strict two-phase pattern: Plan then Execute.

1. Actuary uploads document in chat
2. File saved to S3 input bucket, document parsed to LLM-readable format
3. Agent renders Summary Card (doc name, tables found, rate types detected, confidence score)
4. Agent proposes Extraction Plan (table mapping, rate type, carrier config, column assignments)
5. If actuary confirms plan: agent extracts rates, builds CIR, runs validation
6. If actuary provides corrections: agent revises plan and loops back to step 4
7. Agent renders Rate Table with validation summary and flagged rows highlighted
8. Actuary can click any cell to see Source Preview (PDF crop or Excel range + page/cell ref + confidence)
9. Actuary clicks Approve and Export
10. Agent generates LifePRO CSV, saves to S3 output bucket, renders download button in chat

## Requirements

**Session Entry and Document Ingestion**
- R1. Actuary uploads a PDF or Excel file directly in the chat interface.
- R2. The uploaded file is saved to a configured S3 input bucket and parsed into LLM-readable format using opendataloader-pdf hybrid mode for PDFs and the MCP Excel tool for Excel files.
- R3. Parsing happens asynchronously. The agent notifies the actuary in chat when the document is ready.

**Summary Card**
- R4. After parsing, the agent renders a Summary Card component in chat showing document name, total pages or sheet count, number of tables detected, detected rate types per table, and an overall extraction confidence score.
- R5. The Summary Card is rendered as an interactive UI component via CopilotKit, not plain text.

**Extraction Plan**
- R6. After the Summary Card, the agent proposes an Extraction Plan in chat. For each detected table it states the intended rate type (Age-Duration, Attained-Issue Age, or Declared Interest), the carrier config to be used, and the column-to-field mapping.
- R7. The agent does not begin extraction until the actuary explicitly confirms the plan.
- R8. If the actuary provides corrections or directions, the agent revises the plan and re-presents it. This loop repeats until the actuary confirms.
- R9. When the agent cannot confidently determine a table rate type or column mapping, it asks the actuary a plain-language clarifying question in chat and waits for the answer before including that table in the plan.

**Rate Table Rendering**
- R10. After plan confirmation and extraction, the agent renders the extracted rate table as an interactive table component in chat with sortable columns and full data visible.
- R11. The validation summary is shown alongside the table: total rows, flagged row count, and the reason for each flag such as rate out of expected range, missing required field, or column order mismatch.
- R12. Flagged rows are visually highlighted in the table with a row-level color indicator.

**Source Cross-Reference Preview**
- R13. Every rate cell in the rendered table is clickable.
- R14. Clicking a cell triggers a Source Preview component inline in chat showing:
  - For PDF source: source file name, page number, bounding box coordinates, and confidence score. No image crop is generated; metadata is sufficient for the actuary to locate the source in the original document.
  - For Excel source: source file name, sheet name, cell reference, confidence score, and a rendered mini-table of the surrounding cell range with the source cell highlighted.
- R15. The source preview renders as a CopilotKit UI component inline in chat, not as a separate file or window.

**Approval and Export**
- R16. The rendered table includes an Approve and Export button.
- R17. On approval, the agent generates the LifePRO-formatted CSV and saves it to the configured S3 output bucket.
- R18. After export, the agent renders a download button in chat linking directly to the output file in S3.
- R19. Approval is all-or-nothing per document. The actuary approves the full extracted output, not individual rows.

**Unknown Format Handling**
- R20. When the agent encounters an unknown format or unresolvable mapping during extraction (after plan confirmation), it stops and asks the actuary in chat before proceeding. The agent never guesses silently. (R9 covers the same behavior at plan-generation time.)
- R21. Actuary answers are stored back into the carrier config so the same question is not asked again for the same carrier or format.

**Progress Feedback**
- R22. During each async operation (document parsing, plan generation, extraction, export), the agent renders a progress indicator in chat. The actuary is never left with a silent interface during a wait of more than 2 seconds.

## Success Criteria

- An actuary can upload a rate card, review the extraction plan, review the extracted table, trace any rate to its source, and approve export without involving a developer.
- Flagged rows are visible before LifePRO import, not after.
- Source preview resolves where a rate came from in one click for both PDF and Excel sources.
- The agent never extracts or exports without explicit actuary approval.

## Scope Boundaries

- No inline cell editing. Actuary approves the full output or provides corrections in chat for re-extraction.
- No partial approval. One approval per document, not per row or per table.
- No developer-facing debug view in v1. This interface is for actuaries only.
- LifePRO import is out of scope. Output is a CSV in S3; LifePRO ingestion is a separate process.
- No email or push notification in v1. Session is synchronous in the chat window.
- Authentication and authorization for the chat interface are out of scope for this requirements doc and must be defined before planning. At minimum, planning must identify: who can access the interface, how the frontend authenticates to the backend, and the IAM identity used for S3 reads/writes.
- Session failure recovery (parsing errors, mid-session timeouts, re-extraction failures) and maximum clarification loop iterations are out of scope for v1 definition. Planning must decide whether failed sessions are retried automatically, require a page refresh, or surface an error state in chat.
- Each session processes one document. Uploading a second document before completing the first is out of scope for v1. Multi-document session support is a future enhancement.

## Key Decisions

- Plan-before-extract: Agent always proposes an Extraction Plan and waits for approval. Rationale: actuaries need to understand what the agent is about to do; silent extraction produces the same zero-visibility problem as the current pipeline.
- All-or-nothing approval: No partial row approval in v1. Corrections are handled by directing the agent in chat, which triggers re-extraction. Accepted trade-off: if re-extraction takes more than ~60 seconds, actuaries with minor corrections may abandon the workflow. Monitor re-extraction times in early use; row-level override is the natural v2 unlock if rejections are frequent.
- CopilotKit Generative UI as rendering layer: Agent pushes interactive components mid-conversation via the AG-UI protocol. Backend agent is implemented using Google ADK or LangGraph, which both support AG-UI / CopilotKit integration. Keeps the full workflow in one chat window with no context switching.
- S3 as file boundary: Input upload goes to S3 input bucket; output CSV goes to S3 output bucket. Consistent with existing Lambda architecture; decouples UI from file storage.

## Dependencies and Assumptions

- opendataloader-pdf hybrid mode must be running locally on port 5002 for production-grade table accuracy (0.928 TEDS). Local mode at 0.489 is insufficient.
- Provenance Sidecar (Idea 6 in ideation doc) must be implemented. Source preview R14 reads per-rate-atom bounding box and cell reference data from the sidecar. The current pdf_parser.py implementation does not preserve per-element bounding box data from opendataloader-pdf output; the Provenance Sidecar implementation must extend or replace the parser to capture bbox fields.
- Canonical Intermediate Representation (Idea 1) should be in place. Rate table rendering R10 and validation R11 operate on CIR data, not raw parser output.
- Backend agent is implemented using Google ADK or LangGraph via the AG-UI protocol, both of which have confirmed CopilotKit compatibility. LiteLlm/LlmAgent is no longer the assumed backend.
- No React/Next.js/CopilotKit frontend exists in this repository. The generative UI layer is a greenfield frontend build; planning must scope this investment before scheduling any UI requirements (R5, R10, R14, R15).
- CIR and Provenance Sidecar are hard prerequisites with no fallback in v1. If either is not in place when UI development begins, R10 and R11 (CIR dependency) and R14 and R15 (Sidecar dependency) cannot be implemented. No fallback to raw parser output is defined.
- R21 (carrier config write-back) requires the Config-First Carrier YAML system (Idea 2 in ideation doc) to exist first. If YAML configs are not in place, R21 cannot be implemented and carrier config learning must be deferred.
- S3 bucket configuration (paths, IAM permissions) is assumed to exist or be provisioned separately.

## Outstanding Questions

### Resolve Before Planning

All blocking questions resolved.

### Deferred to Planning
- [Affects R2, R17][Technical] S3 bucket naming conventions, IAM role scope, and presigned URL TTL for the R18 download button. (Separate input/output buckets are already decided in Key Decisions.)
- [Affects R2][Technical] S3 upload path: browser uploads directly to S3 via presigned PUT URL, or through a backend proxy? Determines IAM scope, upload size limits, and security boundary for file ingestion.
- [Affects R5, R10, R14][Technical] React and Next.js component design for Summary Card, Rate Table, and Source Preview, and how CopilotKit useFrontendTool state transitions map to each loading state.
- [Affects R21][Technical] Write-back to carrier YAML config, file path conventions, and conflict handling for concurrent sessions.
- [Affects R4][Technical] Define the extraction confidence score: what it measures (table detection confidence, column mapping certainty, or aggregate of per-cell scores), the scale (0–1 or 0–100), and how it's computed from opendataloader-pdf output and the YAML matching step.
- [Affects R14][Technical] Excel source preview range size: how many rows and columns surrounding the source cell should be included in the mini-table preview? Define a default (e.g., ±2 rows/cols) or a rule for context-adaptive sizing.

## Next Steps
-> /ce-plan
