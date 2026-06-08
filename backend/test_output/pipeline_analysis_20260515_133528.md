# Pipeline Analysis Report

**Generated:** 2026-05-15 13:35:28 UTC
**Input file:** `2024 Annuitization Mortality with Improvement.xlsx`
**S3 key:** `s3://gen-ai-dev-team/e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx`
**MCP endpoint:** `https://nhaxzsj21e.execute-api.us-east-1.amazonaws.com/mcp/`
**LLM model:** `us.anthropic.claude-sonnet-4-6`

---

## Pipeline Flow

| # | Node | Phase In | Phase Out |
|---|------|-----------|-----------|
| 1 | `chat_node` | `idle` | `idle` |
| 2 | `ingest_node` | `idle` | `plan_ready` |
| 3 | `plan_generation_node` | `plan_ready` | `error` |
| 4 | `start_over_node` | `error` | `idle` |

---

## Node: `chat_node`

**Phase on exit:** `idle`

### State Output

```json
{
  "messages": [
    "content='I\\'ve received 1 file: \"2024 Annuitization Mortality with Improvement.xlsx\". I\\'ll now parse the documents, identify rate formats, and build an extraction plan. I\\'ll share the plan with you once it\\'s ready.' additional_kwargs={} response_metadata={} id='f8fe2efc-d029-4f06-ba2a-0f5d1cfaf066' tool_calls=[] invalid_tool_calls=[]"
  ]
}
```

---

## Node: `ingest_node`

**Phase on exit:** `plan_ready`

### State Output

```json
{
  "phase": "plan_ready",
  "documents": [
    {
      "doc_id": "excel:2024 Annuitization Mortality with Improvement.xlsx",
      "filename": "2024 Annuitization Mortality with Improvement.xlsx",
      "type": "excel",
      "s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx",
      "local_path": "",
      "session_id": "analysis-e2e-001",
      "page_count": 0,
      "table_count": 9,
      "sheet_names": [
        "Input",
        "Qx Table",
        "Annuity_Due @1%",
        "Annuity",
        "PV@1%",
        "NPV@1",
        "Cumulative_Mort_Imp_Scale",
        "Base_Mortality_Rate",
        "Mortality_Improvement_Scale"
      ]
    }
  ],
  "render_summary_card": {
    "doc_name": "2024 Annuitization Mortality with Improvement.xlsx",
    "page_count": 0,
    "table_count": 9,
    "rate_types": [],
    "confidence_score": 0.0
  }
}
```

### MCP Tool Calls

#### `get_workbook_metadata` — 13:35:37.536

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx"}
```
**Output (OK):**
```
[{"type": "text", "text": "{\"filename\":\"2024 Annuitization Mortality with Improvement.xlsx\",\"sheets\":[{\"name\":\"Input\",\"rows\":3,\"cols\":3},{\"name\":\"Qx Table\",\"rows\":85,\"cols\":165},{\"name\":\"Annuity_Due @1%\",\"rows\":88,\"cols\":165},{\"name\":\"Annuity\",\"rows\":13,\"cols\":165},{\"name\":\"PV@1%\",\"rows\":85,\"cols\":165},{\"name\":\"NPV@1\",\"rows\":85,\"cols\":165},{\"name\":\"Cumulative_Mort_Imp_Scale\",\"rows\":85,\"cols\":165},{\"name\":\"Base_Mortality_Rate\",\"rows\":127,\"cols\":7},{\"name\":\"Mortality_Improvement_Scale\",\"rows\":126,\"cols\":3}]}", "id": "lc_e84d69f8-33c2-402e-b6c6-e4ef36dd639f"}]
```

---

## Node: `plan_generation_node`

**Phase on exit:** `error`

### State Output

```json
{
  "phase": "error",
  "error": "Unsupported function\n\n<backend.tests.test_e2e_analysis._TracedTool object at 0x000001FF4E17F550>\n\nFunctions must be passed in as Dict, pydantic.BaseModel, or Callable. If they're a dict they must either be in OpenAI function format or valid JSON schema with top-level 'title' key."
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
  "error": "Unsupported function\n\n<backend.tests.test_e2e_analysis._TracedTool object at 0x000001FF4E17F550>\n\nFunctions must be passed in as Dict, pydantic.BaseModel, or Callable. If they're a dict they must either be in OpenAI function format or valid JSON schema with top-level 'title' key."
}
```

---

## MCP Call Summary

| Tool | Calls |
|------|-------|
| `get_workbook_metadata` | 1 |

