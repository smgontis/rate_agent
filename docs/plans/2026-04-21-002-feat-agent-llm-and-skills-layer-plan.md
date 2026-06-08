---
title: "feat: LLM Backbone, System Prompt, and Agent Skills Layer for Rate Extraction Agent"
type: feat
status: active
date: 2026-04-21
origin: docs/plans/2026-04-21-001-feat-generative-ui-chat-interface-plan.md
---

# feat: LLM Backbone, System Prompt, and Agent Skills Layer for Rate Extraction Agent

## Overview

The current backend agent (`backend/src/agent/`) has no LLM integration at all. `plan_generation_node` is a deterministic YAML lookup; `langchain-aws` is in `pyproject.toml` but never imported or called. There is no system prompt, no agent "skills" file, and no LLM tool definitions. This plan adds the missing LLM backbone (`ChatBedrockConverse`), a domain-grounded system prompt, and a structured set of agent skills/tools that the LLM calls during plan generation and mid-extraction clarification.

## Problem Frame

Unit 7 of the existing plan states: *"uses the Carrier YAML engine to match carrier config, or falls back to LLM-assisted mapping for unknown carriers."* That fallback was never built. The current code handles unknown carriers by appending a `needs_clarification: True` flag to the plan table — but the LLM that would interpret carrier data, reason about ambiguous rate types, and generate the structured Extraction Plan output was never introduced. The result is an agent that can only work with carriers it already has YAML configs for; it cannot learn from the document itself.

Additionally, there is no place in the codebase that defines what the agent is, what domain knowledge it should apply, or how it should respond — no `system_prompt`, no skills description, and no `CLAUDE.md`-equivalent for the LLM. The LangGraph HITL gates (`copilotkit_interrupt`) work, but the reasoning between gates is absent.

## Requirements Trace

Carried forward from the parent plan:
- R6. Extraction Plan includes per-table rate type, carrier config used, and column-to-field mapping — this requires LLM reasoning for documents that partially or fully lack a known carrier YAML.
- R7. Agent does not extract until actuary explicitly confirms the plan — the LLM must produce a plan for the HITL gate to confirm.
- R9. Unknown rate type or column mapping → agent asks clarifying question(s) — this requires LLM reasoning, not hardcoded rules.
- R20. Unknown format mid-extraction → agent stops and asks before proceeding — same.
- R21. Actuary answers written back into carrier YAML — the LLM must interpret the answer and call the write-back tool.

New success criterion for this plan:
- R-LLM-1. The plan generation node calls a Bedrock LLM model with structured output to produce the `ExtractionPlanData`.
- R-LLM-2. A domain system prompt is in place that grounds the LLM in insurance rate card terminology, the CIR schema, and the carrier YAML conventions.
- R-LLM-3. Agent skills (LangGraph tools bound to the LLM) exist for: looking up a carrier YAML, writing back a clarification answer, asking the actuary a batch clarifying question, and requesting a source preview.
- R-LLM-4. The LLM can reason about unknown carriers from the parsed document content alone and produce a partial plan with `needs_clarification` markers.

## Scope Boundaries

- This plan does not change the HITL gate mechanism (`copilotkit_interrupt`). The LLM populates the data that goes into HITL; it does not replace HITL.
- This plan does not add a new LangGraph node topology — all changes are within the existing node implementations.
- This plan does not add multi-agent orchestration or subgraphs; the single-graph topology from the parent plan is preserved.
- Streaming token output to the frontend is not in scope; only structured state snapshots are emitted.

### Deferred to Separate Tasks

- Prompt tuning and few-shot examples for specific carriers: separate sprint once the LLM backbone is in place and real-document test results are available.
- LangGraph tool calling history / memory between sessions: future enhancement using a persistent checkpointer.

## Context & Research

### Relevant Code and Patterns

- `backend/src/agent/nodes/plan.py` — `plan_generation_node` is currently a pure rule-based function (`_build_extraction_plan`). This is the primary site of change.
- `backend/src/agent/nodes/extract.py` — `_run_extraction` already calls `copilotkit_interrupt` for unknown columns; the LLM tool call for carrier write-back replaces the hardcoded `cfg.write_back` call here.
- `backend/src/config/engine.py` — `CarrierConfig.load()` and `CarrierConfig.write_back()` are the tool implementation targets.
- `backend/pyproject.toml` — `langchain-aws>=0.2.0` is already declared; no new package needed. `langchain-core>=0.3.0` provides `@tool` decorator.
- `backend/src/agent/state.py` — `AgentState` extends `CopilotKitState`; `messages` field is inherited from `CopilotKitState` and available for LangChain message passing.
- Memory project note: AWS Bedrock (`ChatBedrockConverse`) is the team's LLM provider; credentials via IAM role profile; `BEDROCK_MODEL_ID` env var; `include_raw=True` pattern for structured output.

### Institutional Learnings

- LAI-866 proven pattern: `ChatBedrockConverse.with_structured_output(PydanticModel, include_raw=True)` + `safe_json_parse()` trailing-comma fix. This exact pattern must be used for structured plan output.
- AWS credentials via IAM role profile — no hardcoded keys, no `OPENAI_API_KEY`.
- `langchain-aws` `ChatBedrockConverse` is the correct class (not `ChatOpenAI` or `ChatAnthropic`).

### External References

- `langchain-aws` `ChatBedrockConverse` documentation: `langchain_aws.ChatBedrockConverse` with `model_id`, `region_name`, and optional `beta_use_converse_api=True`.
- LangChain tool calling pattern: `llm.bind_tools([tool_fn])` then `llm.invoke(messages)` returns `AIMessage` with `tool_calls` field.
- LangGraph `ToolNode`: `from langgraph.prebuilt import ToolNode` — dispatches tool calls from an AI message automatically.

## Key Technical Decisions

- **`ChatBedrockConverse` with structured output for plan generation**: The plan generation LLM call uses `.with_structured_output(ExtractionPlanData, include_raw=True)` so the raw LLM output is available for logging and fallback. `ExtractionPlanData` is a new Pydantic model defined in `plan.py`.
- **System prompt as a module-level constant in `plan.py`**: The system prompt is a Python string constant at the top of `plan.py`, not a separate file. It is short (under 30 lines), domain-specific, and tightly coupled to the plan generation logic. A separate `skills.md` or prompt file adds indirection without value at this stage.
- **Agent skills as `@tool`-decorated functions, NOT a separate `skills.md` document**: In LangGraph, "skills" are LangChain tools — Python functions decorated with `@tool` and bound to the LLM via `llm.bind_tools(...)`. There is no concept of a markdown `skills.md` in LangGraph's architecture. The equivalent of a "skills file" is `backend/src/agent/tools/` — the tool functions defined there are what the LLM can invoke.
- **LLM is only invoked in `plan_generation_node`**: The extraction, export, and ingest nodes remain deterministic. Only plan generation needs LLM reasoning; everything else is rule-based or HITL-driven.
- **Tool dispatch via manual tool-call handling, not `ToolNode`**: Because `plan_generation_node` is async and needs tight control over which tools it calls (carrier lookup, write-back), tool calls are dispatched manually inside the node rather than routing to a `ToolNode` in the graph. This preserves the existing flat graph topology.
- **`safe_json_parse` helper for structured output fallback**: Carry forward the LAI-866 `include_raw=True` + `safe_json_parse` pattern. If Bedrock returns a malformed JSON trailing comma, the raw text is corrected and re-parsed before raising.
- **`ExtractionPlanData` replaces the raw `dict` in `_build_extraction_plan`**: A Pydantic model for the LLM's structured output makes the contract between LLM and HITL gate explicit and type-checked.

## Open Questions

### Resolved During Planning

- **Q1 — Where does the system prompt live?** Module-level constant in `plan.py`. Rationale: it belongs with the code that uses it; it is not shared across modules; a separate file adds no value at this size.
- **Q2 — What does "skills" mean in this codebase?** LangChain `@tool` functions bound to the LLM via `bind_tools`. Not a markdown file. The existing `backend/src/agent/tools/` directory is the correct home.
- **Q3 — Which nodes call the LLM?** Only `plan_generation_node`. All others are deterministic.
- **Q4 — What Pydantic model does the LLM return?** A new `ExtractionPlanData` model defined in `plan.py`, covering the same fields as the current `dict` returned by `_build_extraction_plan`.
- **Q5 — How does the LLM know about carrier YAML contents?** The node passes the full parsed doc summary and the resolved carrier YAML fields (if a match is found) as part of the user message content. The LLM does not call `CarrierConfig.load()` directly — the node looks it up deterministically first and provides the result in context.

### Deferred to Implementation

- Exact `BEDROCK_MODEL_ID` value: user will confirm before this unit runs. Placeholder: `BEDROCK_MODEL_ID` env var, default `"us.anthropic.claude-sonnet-4-6"`.
- Whether to add a `ToolNode` for a second LLM agent pass (multi-turn within plan generation) if the first structured output call fails: defer until real-document testing reveals failure rate.
- Few-shot examples to include in the system prompt for specific carrier formats: post-implementation sprint.

## Output Structure

No new top-level directories. Changes are within existing backend structure:

```
backend/src/agent/
├── nodes/
│   └── plan.py           (add LLM call, ExtractionPlanData model, system prompt constant)
├── tools/
│   ├── s3.py             (unchanged)
│   └── agent_tools.py    (NEW: @tool definitions for carrier lookup, write-back, clarify)
└── state.py              (unchanged)
```

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for review, not implementation specification. The implementing agent should treat it as context, not code to reproduce.*

```
plan_generation_node:
  1. Build context: carrier YAML lookup (deterministic, passed as context text)
  2. Invoke LLM:
       llm = ChatBedrockConverse(model_id=BEDROCK_MODEL_ID)
             .bind_tools([lookup_carrier_tool, ask_clarifying_questions_tool])
             .with_structured_output(ExtractionPlanData, include_raw=True)
       result = await llm.ainvoke([SystemMessage(SYSTEM_PROMPT), HumanMessage(context)])
  3. If result has tool_calls: dispatch manually (lookup carrier / ask clarifying)
  4. Validate result with safe_json_parse; fall back to partial plan on failure
  5. Return extraction_plan dict from ExtractionPlanData.model_dump()

ExtractionPlanData (Pydantic):
  tables: list[TablePlanEntry]
  unknowns: list[UnknownEntry]
  summary_card: SummaryCardData
  pending_correction: str | None

System prompt (constant in plan.py, ~20 lines):
  - Role: insurance rate extraction specialist
  - Domain: LifePRO, Age-Duration / Attained-Age / Declared Interest schemas
  - CIR schema field names
  - Instruction: always produce ExtractionPlanData; flag unknowns rather than guessing
  - Instruction: never invent rate values; work only from the parsed document
```

## Implementation Units

---

- [ ] **Unit A: `ExtractionPlanData` Pydantic Models and System Prompt Constant**

**Goal:** Define the typed output contract for the LLM and the domain system prompt that grounds it. No LLM wiring yet — just the data models and prompt text that Unit B depends on.

**Requirements:** R-LLM-1, R-LLM-2, R6

**Dependencies:** None

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`
- Test: `backend/tests/test_agent_graph.py` (extend with model serialization tests)

**Approach:**
- Define `TablePlanEntry`, `UnknownEntry`, `SummaryCardData`, and `ExtractionPlanData` as Pydantic v2 models inside `plan.py` (or a sibling `plan_models.py` if the file grows large). These replace the raw `dict` currently returned by `_build_extraction_plan`.
- `TablePlanEntry` fields: `table_id: str`, `rate_type: str`, `carrier_config_name: str | None`, `column_assignments: dict[int, str]`, `confidence: float`, `needs_clarification: bool`.
- `UnknownEntry` fields: `table_id: str`, `question: str`.
- `SummaryCardData` fields: `source_file: str`, `table_count: int`, `rate_types: list[str]`, `confidence_score: float`.
- `ExtractionPlanData` fields: `tables: list[TablePlanEntry]`, `unknowns: list[UnknownEntry]`, `summary_card: SummaryCardData`, `pending_correction: str | None`.
- Define `SYSTEM_PROMPT` as a module-level string constant. Content: role statement (insurance rate extraction specialist), CIR schema reference (Age-Duration, Attained-Age, Declared Interest field names), carrier YAML conventions, and two behavioral rules: (1) always return a structured `ExtractionPlanData`; (2) mark unmappable columns as `needs_clarification: True` rather than guessing.

**Patterns to follow:**
- LAI-866 Pydantic v2 models with `model_validate()`, no mutable defaults.
- Existing `RateAtom` in `backend/src/cir/schema.py` as the style reference.

**Test scenarios:**
- Happy path: `ExtractionPlanData` round-trips through `model_dump()` / `model_validate()` without loss.
- Happy path: `TablePlanEntry` with `needs_clarification=True` serializes correctly.
- Edge case: `ExtractionPlanData` with an empty `tables` list is valid (not a `ValidationError`).
- Edge case: `TablePlanEntry.column_assignments` with integer keys survives `model_dump()` / `model_validate()` (JSON serializes int keys as strings; verify Pydantic coerces them back on re-validate).

**Verification:**
- `ExtractionPlanData` can represent all three known carrier formats (Age-Duration, Attained-Age, Declared Interest) without schema extension.
- `SYSTEM_PROMPT` is a non-empty string constant importable from `plan.py`.

---

- [ ] **Unit B: `ChatBedrockConverse` LLM Call in `plan_generation_node`**

**Goal:** Replace the deterministic `_build_extraction_plan` helper with an LLM call that produces a structured `ExtractionPlanData`. The node still does the deterministic carrier YAML lookup first and passes the result as context to the LLM.

**Requirements:** R-LLM-1, R-LLM-2, R6, R9

**Dependencies:** Unit A (models and system prompt)

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`
- Test: `backend/tests/test_agent_graph.py` (extend with LLM call mock tests)

**Approach:**
- In `plan_generation_node`, before calling the LLM, run the deterministic carrier YAML lookups for all tables (same logic as current `_build_extraction_plan`). Build a context string that includes: parsed doc metadata (table count, column headers per table, first 3 rows per table), and for each table where a carrier YAML was found, include the `column_roles` and `rate_type` from that config as ground-truth context.
- Build the `ChatBedrockConverse` instance from `BEDROCK_MODEL_ID` env var. Call `.with_structured_output(ExtractionPlanData, include_raw=True)`.
- Invoke the LLM with `[SystemMessage(SYSTEM_PROMPT), HumanMessage(context_string)]`. Use `.ainvoke()` for async compatibility.
- Apply `safe_json_parse` on `raw_output["raw"].content` if the structured output parse fails (trailing-comma fix from LAI-866 pattern).
- Replace the return value of `plan_generation_node` with `extraction_plan.model_dump()` from the `ExtractionPlanData` result.
- Retain the existing `_infer_carrier` helper as a pre-LLM heuristic — pass its result into context rather than discarding it.

**Execution note:** Test with a mock LLM (`langchain_core.language_models.fake.FakeListChatModel` or `MagicMock`) returning a valid `ExtractionPlanData` JSON before running against real Bedrock.

**Patterns to follow:**
- LAI-866: `ChatBedrockConverse.with_structured_output(PydanticModel, include_raw=True)` + `safe_json_parse()`.
- `backend/src/config/engine.py` `CarrierConfig.load()` for the deterministic pre-pass.

**Test scenarios:**
- Happy path: mock LLM returns a valid `ExtractionPlanData` JSON; `plan_generation_node` returns `{"phase": "plan_ready", "extraction_plan": {...}}` with all fields populated.
- Happy path: carrier YAML found for all tables; context string passed to LLM includes `column_roles` from the YAML; LLM confirms the mapping; no `unknowns` in output.
- Edge case: mock LLM returns a JSON string with a trailing comma; `safe_json_parse` corrects it; `ExtractionPlanData` is recovered without raising.
- Edge case: `BEDROCK_MODEL_ID` env var is unset; node raises a descriptive `RuntimeError("BEDROCK_MODEL_ID environment variable is required")`, not a generic `KeyError`.
- Error path: LLM raises a `botocore.exceptions.ClientError` (e.g., throttling); `plan_generation_node` catches it, sets `state.error`, and returns `{"phase": "error", "error": "LLM call failed: ..."}`.
- Integration: with a real Bedrock call (skipped in CI via `pytest.mark.integration`), feed the Navigator PDF parsed output; assert `ExtractionPlanData` is returned with at least one non-empty `tables` entry.

**Verification:**
- `plan_generation_node` no longer calls `_build_extraction_plan` directly; that helper is replaced or removed.
- `state.extraction_plan` after the node run contains all fields defined in `ExtractionPlanData`.
- The HITL gate (`plan_confirmation_hitl_node`) works unchanged because `extraction_plan` dict shape is preserved.

---

- [ ] **Unit C: Agent Tools — Carrier Lookup, Write-Back, and Clarifying Questions**

**Goal:** Define the three LangChain `@tool` functions that the LLM may call during plan generation. Add them to `backend/src/agent/tools/agent_tools.py`. Bind them to the LLM in `plan_generation_node` and add manual dispatch logic.

**Requirements:** R-LLM-3, R9, R20, R21

**Dependencies:** Unit B (LLM call in place)

**Files:**
- Create: `backend/src/agent/tools/agent_tools.py`
- Modify: `backend/src/agent/nodes/plan.py` (bind tools, add dispatch loop)
- Test: `backend/tests/test_agent_tools.py` (new)

**Approach:**
- `agent_tools.py` defines three tools:
  1. `lookup_carrier(carrier_name: str) -> dict` — calls `CarrierConfig.load(carrier_name)` and returns `{"carrier_name", "rate_type", "column_roles", "select_and_ultimate"}`. Returns `{"error": "not found"}` (not raises) when carrier is unknown, so the LLM can handle the gap gracefully.
  2. `write_back_carrier_answer(carrier_name: str, column_index: int, field_name: str) -> dict` — calls `CarrierConfig.load(carrier_name).write_back("column_roles", {**existing, column_index: field_name})`. Returns `{"status": "ok"}` or `{"error": "..."}`.
  3. `ask_clarifying_questions(questions: list[str]) -> None` — a "pass-through" tool that signals to the node that it should trigger the HITL batch question interrupt. Returns `None`; the node detects this tool call and invokes `copilotkit_interrupt` with the questions list.
- In `plan_generation_node`, after the initial LLM call, check `result.additional_kwargs.get("tool_calls")`. Dispatch each tool call manually: call the matching function from `agent_tools.py`, append the tool result as a `ToolMessage` to the message list, then re-invoke the LLM with the updated messages until no more tool calls are present or a maximum of 5 dispatch rounds is reached.
- The `ask_clarifying_questions` tool terminates the dispatch loop: when detected, call `copilotkit_interrupt` with the question list and wait for the actuary's answer before continuing.

**Patterns to follow:**
- LangChain `@tool` decorator from `langchain_core.tools`.
- `ToolMessage` from `langchain_core.messages` for tool result injection.
- Existing `CarrierConfig.load()` and `CarrierConfig.write_back()` in `backend/src/config/engine.py`.

**Test scenarios:**
- Happy path: `lookup_carrier("cfo")` returns a dict with non-empty `column_roles` matching the `cfo.yaml` file.
- Happy path: `lookup_carrier("unknown_carrier")` returns `{"error": "not found"}` without raising an exception.
- Happy path: `write_back_carrier_answer("cfo", 5, "band")` updates the in-memory `CarrierConfig` and writes the new `column_roles` to the YAML file; subsequent `lookup_carrier("cfo")` call returns `column_roles` containing `{5: "band"}`.
- Happy path: mock LLM returns a tool call for `lookup_carrier`; dispatch loop calls the tool, appends `ToolMessage`, re-invokes LLM, and returns `ExtractionPlanData` on the second round.
- Edge case: dispatch loop reaches 5 rounds without the LLM returning a final `ExtractionPlanData`; node exits the loop and returns the last partial plan with all unresolved tables marked `needs_clarification: True`.
- Integration: `ask_clarifying_questions` tool call in the dispatch loop causes `copilotkit_interrupt` to be called with the questions list; after a mock `respond()` the loop continues and returns a complete `ExtractionPlanData`.

**Verification:**
- `agent_tools.py` exports exactly three functions decorated with `@tool`.
- Tool dispatch loop in `plan_generation_node` handles 0, 1, and 2 successive tool calls correctly.
- `write_back_carrier_answer` is idempotent: calling it twice with the same args produces no error.

---

## System-Wide Impact

- **Interaction graph:** `plan_generation_node` now has an async LLM call. The LangGraph graph topology is unchanged; no new nodes or edges. `extraction_node` and `export_node` are unaffected.
- **Error propagation:** LLM errors (throttling, timeout, malformed output) are caught inside `plan_generation_node` and set `state.error` + `state.phase = "error"`. The existing HITL gate and all downstream nodes are unaffected.
- **State lifecycle risks:** `ExtractionPlanData.model_dump()` produces the same key structure as the existing `dict`; `plan_confirmation_hitl_node` reads `state.extraction_plan` as a dict and is not sensitive to which keys are present. No state migration needed.
- **API surface parity:** The AG-UI endpoint shape and FastAPI routes are unchanged. The LLM call is internal to `plan_generation_node`.
- **Integration coverage:** The `safe_json_parse` fallback path is only exercised by a Bedrock response with a trailing comma; this cannot be tested with a mock LLM. Mark the trailing-comma scenario as a manual verification item in Unit B.
- **Unchanged invariants:** HITL gates (`copilotkit_interrupt`), the carrier YAML engine, the CIR schema, the provenance sidecar, and the export node are all unchanged by this plan.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| Bedrock `ChatBedrockConverse` structured output may return partial or mismatched fields for novel carrier formats | `include_raw=True` + `safe_json_parse` gives a recovery path. Partial outputs fall back to `needs_clarification: True` on unmapped tables. |
| LLM call adds ~2–5s latency to plan generation | `copilotkit_emit_state({"phase": "plan_ready"})` is called before the LLM call to show a progress indicator (R22). Total latency within the actuary-facing wait for a plan review is acceptable. |
| `write_back_carrier_answer` uses the in-process file lock; a test that writes to `cfo.yaml` may corrupt the shared test fixture | Tests for `write_back_carrier_answer` must use a temporary YAML copy, not the real `carriers/cfo.yaml`. Use `tmp_path` pytest fixture. |
| `BEDROCK_MODEL_ID` env var unset in CI/CD | Unit B raises a descriptive error. CI tests must mock the LLM (`FakeListChatModel`); no real Bedrock calls in CI. |
| Tool dispatch loop could block the event loop for > 5s on multiple tool rounds | Cap at 5 dispatch rounds. Log a warning if the cap is hit. |

## Documentation / Operational Notes

- `backend/.env.example` must include `BEDROCK_MODEL_ID` (alongside `INPUT_BUCKET`, `OUTPUT_BUCKET`). Add a comment: `# Bedrock model ID, e.g. us.anthropic.claude-sonnet-4-6`.
- The three tools in `agent_tools.py` constitute the full "skills" of the rate extraction agent. To add a new skill (e.g., sheet-name detection for Excel), add a `@tool` function here and bind it in `plan_generation_node`.
- The system prompt (`SYSTEM_PROMPT` constant in `plan.py`) is the right place to add few-shot examples for specific carrier formats once real-document testing identifies common failure cases.

## Sources & References

- **Parent plan:** [docs/plans/2026-04-21-001-feat-generative-ui-chat-interface-plan.md](docs/plans/2026-04-21-001-feat-generative-ui-chat-interface-plan.md)
- **Carrier YAML engine:** `backend/src/config/engine.py`
- **Plan generation node:** `backend/src/agent/nodes/plan.py`
- **Extract node (mid-extraction HITL):** `backend/src/agent/nodes/extract.py`
- **CIR schema (field name reference for system prompt):** `backend/src/cir/schema.py`
- **LAI-866 pattern reference:** memory note `project_aws_bedrock.md` — `ChatBedrockConverse.with_structured_output(PydanticModel, include_raw=True)`
