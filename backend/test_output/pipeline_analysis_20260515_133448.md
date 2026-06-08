# Pipeline Analysis Report

**Generated:** 2026-05-15 13:34:48 UTC
**Input file:** `2024 Annuitization Mortality with Improvement.xlsx`
**S3 key:** `s3://gen-ai-dev-team/e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx`
**MCP endpoint:** `https://nhaxzsj21e.execute-api.us-east-1.amazonaws.com/mcp/`
**LLM model:** `us.anthropic.claude-sonnet-4-6`

---

## Pipeline Flow

| # | Node | Phase In | Phase Out |
|---|------|-----------|-----------|
| 1 | `chat_node` | `idle` | `idle` |
| 2 | `ingest_node` | `idle` | `error` |
| 3 | `plan_generation_node` | `error` | `error` |
| 4 | `start_over_node` | `error` | `idle` |

---

## Node: `chat_node`

**Phase on exit:** `idle`

### State Output

```json
{
  "messages": [
    "content='I\\'ve received 1 file: \"2024 Annuitization Mortality with Improvement.xlsx\". I\\'ll now parse the documents, identify rate formats, and build an extraction plan. I\\'ll share the plan with you once it\\'s ready.' additional_kwargs={} response_metadata={} id='054885dd-0264-41d5-a2af-29bdba499fa7' tool_calls=[] invalid_tool_calls=[]"
  ]
}
```

---

## Node: `ingest_node`

**Phase on exit:** `error`

### State Output

```json
{
  "phase": "error",
  "error": "\"StructuredTool\" object has no field \"ainvoke\""
}
```

---

## Node: `plan_generation_node`

**Phase on exit:** `error`

### State Output

```json
{
  "phase": "error",
  "error": "No documents available for plan generation."
}
```

---

## Node: `start_over_node`

**Phase on exit:** `idle`

### State Output

```json
{
  "phase": "idle",
  "extraction_plan": null,
  "documents": [],
  "s3_keys": [],
  "cir_document": null,
  "sidecar": null,
  "validation_result": null,
  "correction_count": 0,
  "pending_clarification_questions": null,
  "pending_clarification_answers": null,
  "error": "No documents available for plan generation."
}
```

