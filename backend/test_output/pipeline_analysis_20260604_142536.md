# Pipeline Analysis Report

**Generated:** 2026-06-04 14:25:36 UTC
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
| 3 | `chat_node` | `plan_ready` | `plan_ready` |

---

## Node: `chat_node`

**Phase on exit:** `idle`

### State Output

```json
{
  "messages": [
    "content='I\\'ve received 1 file: \"2024 Annuitization Mortality with Improvement.xlsx\". I\\'ll now parse the documents, identify rate formats, and build an extraction plan. I\\'ll share the plan with you once it\\'s ready.' additional_kwargs={} response_metadata={} id='db8b4621-b103-4930-a670-88b52039d13f' tool_calls=[] invalid_tool_calls=[]"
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
      ],
      "table_summaries": []
    }
  ],
  "agent_steps": [
    {
      "label": "Parsing document",
      "detail": "2024 Annuitization Mortality with Improvement.xlsx",
      "status": "done"
    }
  ],
  "render_summary_card": {
    "doc_name": "2024 Annuitization Mortality with Improvement.xlsx",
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
    ],
    "table_summaries": [],
    "rate_types": [],
    "confidence_score": 0.0
  }
}
```

### MCP Tool Calls

#### `get_workbook_metadata` — 14:25:53.278

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx"}
```
**Output (OK):**
```
[{"type": "text", "text": "{\"filename\":\"2024 Annuitization Mortality with Improvement.xlsx\",\"sheets\":[{\"name\":\"Input\",\"rows\":3,\"cols\":3},{\"name\":\"Qx Table\",\"rows\":85,\"cols\":165},{\"name\":\"Annuity_Due @1%\",\"rows\":88,\"cols\":165},{\"name\":\"Annuity\",\"rows\":13,\"cols\":165},{\"name\":\"PV@1%\",\"rows\":85,\"cols\":165},{\"name\":\"NPV@1\",\"rows\":85,\"cols\":165},{\"name\":\"Cumulative_Mort_Imp_Scale\",\"rows\":85,\"cols\":165},{\"name\":\"Base_Mortality_Rate\",\"rows\":127,\"cols\":7},{\"name\":\"Mortality_Improvement_Scale\",\"rows\":126,\"cols\":3}]}", "id": "lc_f620058d-c355-45fc-9d33-cd604049380d"}]
```

---

## Node: `chat_node`

**Phase on exit:** `plan_ready`

### State Output

```json
{}
```

---

## MCP Call Summary

| Tool | Calls |
|------|-------|
| `get_workbook_metadata` | 1 |

