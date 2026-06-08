# Pipeline Analysis Report

**Generated:** 2026-05-18 08:05:01 UTC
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
| 3 | `plan_generation_node` | `plan_ready` | `plan_ready` |
| 4 | `plan_clarification_hitl_node` | `plan_ready` | `plan_ready` |
| 5 | `plan_generation_node` | `plan_ready` | `plan_ready` |
| 6 | `plan_confirmation_hitl_node` | `plan_ready` | `plan_ready` |
| 7 | `extraction_node` | `plan_ready` | `review_ready` |
| 8 | `approval_hitl_node` | `review_ready` | `approved` |
| 9 | `export_node` | `approved` | `exported` |

---

## Node: `chat_node`

**Phase on exit:** `idle`

### State Output

```json
{
  "messages": [
    "content='I\\'ve received 1 file: \"2024 Annuitization Mortality with Improvement.xlsx\". I\\'ll now parse the documents, identify rate formats, and build an extraction plan. I\\'ll share the plan with you once it\\'s ready.' additional_kwargs={} response_metadata={} id='8900a75e-9620-44a5-a2d1-74d46cf0bed7' tool_calls=[] invalid_tool_calls=[]"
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

#### `get_workbook_metadata` — 08:05:10.892

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx"}
```
**Output (OK):**
```
[{"type": "text", "text": "{\"filename\":\"2024 Annuitization Mortality with Improvement.xlsx\",\"sheets\":[{\"name\":\"Input\",\"rows\":3,\"cols\":3},{\"name\":\"Qx Table\",\"rows\":85,\"cols\":165},{\"name\":\"Annuity_Due @1%\",\"rows\":88,\"cols\":165},{\"name\":\"Annuity\",\"rows\":13,\"cols\":165},{\"name\":\"PV@1%\",\"rows\":85,\"cols\":165},{\"name\":\"NPV@1\",\"rows\":85,\"cols\":165},{\"name\":\"Cumulative_Mort_Imp_Scale\",\"rows\":85,\"cols\":165},{\"name\":\"Base_Mortality_Rate\",\"rows\":127,\"cols\":7},{\"name\":\"Mortality_Improvement_Scale\",\"rows\":126,\"cols\":3}]}", "id": "lc_7ed677e3-1977-44e7-9c58-1f8c62fb2f39"}]
```

---

## Node: `plan_generation_node`

**Phase on exit:** `plan_ready`

### State Output

```json
{
  "pending_clarification_questions": [
    "What Rate ID should be assigned to the output rows generated from this workbook (e.g., a specific policy form code or rate table ID)? The skill requires this to be user-defined and never auto-assigned.",
    "What Rate Type segment code should be used for the generated output rows (e.g., a product code like 'IA', 'DA', or similar)? The skill explicitly prohibits hardcoding this value.",
    "The Input sheet shows Issue Year = 2027 with Mortality Improvement = On. Should the extraction target issue year 2027, a different year, or a range of years?",
    "The computed Qx Table sheet already contains improvement-applied rates for issue ages 40–120 and durations 1–80 (both Male and Female). Should the extraction read from this pre-computed sheet, or should it re-derive rates from scratch using the Base_Mortality_Rate and Mortality_Improvement_Scale source sheets?"
  ],
  "pending_clarification_answers": null
}
```

### MCP Tool Calls

#### `list_drift_alerts` — 08:05:25.077

**Input:**
```json
{}
```
**Output (OK):**
```
"No unresolved drift alerts found."
```

#### `get_workbook_metadata` — 08:05:28.228

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx"}
```
**Output (OK):**
```
[{"type": "text", "text": "{\"filename\":\"2024 Annuitization Mortality with Improvement.xlsx\",\"sheets\":[{\"name\":\"Input\",\"rows\":3,\"cols\":3},{\"name\":\"Qx Table\",\"rows\":85,\"cols\":165},{\"name\":\"Annuity_Due @1%\",\"rows\":88,\"cols\":165},{\"name\":\"Annuity\",\"rows\":13,\"cols\":165},{\"name\":\"PV@1%\",\"rows\":85,\"cols\":165},{\"name\":\"NPV@1\",\"rows\":85,\"cols\":165},{\"name\":\"Cumulative_Mort_Imp_Scale\",\"rows\":85,\"cols\":165},{\"name\":\"Base_Mortality_Rate\",\"rows\":127,\"cols\":7},{\"name\":\"Mortality_Improvement_Scale\",\"rows\":126,\"cols\":3}]}", "id": "lc_c8be7d1b-9f2e-4e5f-8b5b-538bf8da7a74"}]
```

#### `read_data_from_excel` — 08:05:38.757

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx", "sheet_name": "Base_Mortality_Rate", "start_row": 1, "end_row": 20}
```
**Output (OK):**
```
[{"type": "text", "text": "[{\"Base Mortality Rate Tables\":null,\"col_1\":null,\"col_2\":null,\"col_3\":null,\"col_4\":null,\"col_5\":null,\"col_6\":null},{\"Base Mortality Rate Tables\":\"2012IAMF.fac\",\"col_1\":null,\"col_2\":null,\"col_3\":null,\"col_4\":\"2012IAMF.fac\",\"col_5\":null,\"col_6\":null},{\"Base Mortality Rate Tables\":null,\"col_1\":null,\"col_2\":null,\"col_3\":null,\"col_4\":null,\"col_5\":null,\"col_6\":null},{\"Base Mortality Rate Tables\":\"Gender:\",\"col_1\":\"Male\",\"col_2\":null,\"col_3\":null,\"col_4\":\"Gender:\",\"col_5\":\"Female\",\"col_6\":null},{\"Base Mortality Rate Tables\":\"Age[x]\",\"col_1\":\"q x+0\",\"col_2\":\"Age x+0\",\"col_3\":null,\"col_4\":\"Age[x]\",\"col_5\":\"q x+0\",\"col_6\":\"Age x+0\"},{\"Base Mortality Rate Tables\":0,\"col_1\":0.001783,\"col_2\":0,\"col_3\":null,\"col_4\":0,\"col_5\":0.001801,\"col_6\":0},{\"Base Mortality Rate Tables\":1,\"col_1\":0.000446,\"col_2\":1,\"col_3\":null,\"col_4\":1,\"col_5\":0.00045,\"col_6\":1},{\"Base Mortality Rate Tables\":2,\"col_1\":0.000306,\"col_2\":2,\"col_3\":null,\"col_4\":2,\"col_5\":0.000287,\"col_6\":2},{\"Base Mortality Rate Tables\":3,\"col_1\":0.000254,\"col_2\":3,\"col_3\":null,\"col_4\":3,\"col_5\":0.000199,\"col_6\":3},{\"Base Mortality Rate Tables\":4,\"col_1\":0.000193,\"col_2\":4,\"col_3\":null,\"col_4\":4,\"col_5\":0.000152,\"col_6\":4},{\"Base Mortality Rate Tables\":5,\"col_1\":0.000186,\"col_2\":5,\"col_3\":null,\"col_4\":5,\"col_5\":0.000139,\"col_6\":5},{\"Base Mortality Rate Tables\":6,\"col_1\":0.000184,\"col_2\":6,\"col_3\":null,\"col_4\":6,\"col_5\":0.00013,\"col_6\":6},{\"Base Mortality Rate Tables\":7,\"col_1\":0.000177,\"col_2\":7,\"col_3\":null,\"col_4\":7,\"col_5\":0.000122,\"col_6\":7},{\"Base Mortality Rate Tables\":8,\"col_1\":0.000159,\"col_2\":8,\"col_3\":null,\"col_4\":8,\"col_5\":0.000105,\"col_6\":8},{\"Base Mortality Rate Tables\":9,\"col_1\":0.000143,\"col_2\":9,\"col_3\":null,\"col_4\":9,\"col_5\":0.000098,\"col_6\":9},{\"Base Mo
... [681 chars truncated]
```

#### `read_data_from_excel` — 08:05:43.108

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx", "sheet_name": "Mortality_Improvement_Scale", "start_row": 1, "end_row": 20}
```
**Output (OK):**
```
[{"type": "text", "text": "[{\"Mortality Improvement\":null,\"col_1\":null,\"col_2\":null},{\"Mortality Improvement\":\"Improvement_ProjectionScaleG2.fac\",\"col_1\":null,\"col_2\":null},{\"Mortality Improvement\":null,\"col_1\":null,\"col_2\":null},{\"Mortality Improvement\":\"AttainedAge\",\"col_1\":\"Male\",\"col_2\":\"Female\"},{\"Mortality Improvement\":0,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":1,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":2,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":3,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":4,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":5,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":6,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":7,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":8,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":9,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":10,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":11,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":12,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":13,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":14,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":15,\"col_1\":0.01,\"col_2\":0.01}]", "id": "lc_7f6f17c5-2b29-407e-bdb5-bd9680723da9"}]
```

#### `read_data_from_excel` — 08:05:47.362

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx", "sheet_name": "Input"}
```
**Output (OK):**
```
[{"type": "text", "text": "[{\"col_0\":null,\"col_1\":\"Issue Year:\",\"col_2\":2027},{\"col_0\":null,\"col_1\":\"Mortality Improvement\",\"col_2\":\"On\"}]", "id": "lc_011e0e29-0114-4bcb-9a85-7dbc6eea904e"}]
```

#### `search_past_experiences` — 08:05:51.559

**Input:**
```json
{"format_name": "mortality-improvement"}
```
**Output (OK):**
```
"No prior corrections found for 'mortality-improvement'. Proceed with current skill."
```

#### `read_data_from_excel` — 08:06:01.500

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx", "sheet_name": "Qx Table", "start_row": 1, "end_row": 5}
```
**Output (OK):**
```
[{"type": "text", "text": "[{\"Mortality Rates by Issue Age / Projection Year\":null,\"col_1\":null,\"col_2\":null,\"col_3\":null,\"col_4\":null,\"col_5\":null,\"col_6\":null,\"col_7\":null,\"col_8\":null,\"col_9\":null,\"col_10\":0.0020253894318713554,\"col_11\":2.0253894318713552,\"col_12\":null,\"col_13\":null,\"col_14\":null,\"col_15\":null,\"col_16\":null,\"col_17\":null,\"col_18\":null,\"col_19\":null,\"col_20\":null,\"col_21\":null,\"col_22\":null,\"col_23\":null,\"col_24\":null,\"col_25\":null,\"col_26\":null,\"col_27\":null,\"col_28\":null,\"col_29\":null,\"col_30\":null,\"col_31\":null,\"col_32\":null,\"col_33\":null,\"col_34\":null,\"col_35\":null,\"col_36\":null,\"col_37\":null,\"col_38\":null,\"col_39\":null,\"col_40\":null,\"col_41\":null,\"col_42\":null,\"col_43\":null,\"col_44\":null,\"col_45\":null,\"col_46\":null,\"col_47\":null,\"col_48\":null,\"col_49\":null,\"col_50\":null,\"col_51\":null,\"col_52\":null,\"col_53\":null,\"col_54\":null,\"col_55\":null,\"col_56\":null,\"col_57\":null,\"col_58\":null,\"col_59\":null,\"col_60\":null,\"col_61\":null,\"col_62\":null,\"col_63\":null,\"col_64\":null,\"col_65\":null,\"col_66\":null,\"col_67\":null,\"col_68\":null,\"col_69\":null,\"col_70\":null,\"col_71\":null,\"col_72\":null,\"col_73\":null,\"col_74\":null,\"col_75\":null,\"col_76\":null,\"col_77\":null,\"col_78\":null,\"col_79\":null,\"col_80\":null,\"col_81\":null,\"col_82\":null,\"col_83\":null,\"col_84\":null,\"col_85\":null,\"col_86\":null,\"col_87\":null,\"col_88\":null,\"col_89\":null,\"col_90\":null,\"col_91\":null,\"col_92\":null,\"col_93\":null,\"col_94\":null,\"col_95\":null,\"col_96\":null,\"col_97\":null,\"col_98\":null,\"col_99\":null,\"col_100\":null,\"col_101\":null,\"col_102\":null,\"col_103\":null,\"col_104\":null,\"col_105\":null,\"col_106\":null,\"col_107\":null,\"col_108\":null,\"col_109\":null,\"col_110\":null,\"col_111\":null,\"col_112\":null,\"col_113\":null,\"col_114\":null,\"col_115\":null,\"col_116\":null,\"col_117\":null,\"c
... [13599 chars truncated]
```

### LLM Calls

#### Round 1 — 08:05:20.158

**Model:** `us.anthropic.claude-sonnet-4-6`  |  **Messages sent:** 2

- `system` (10230 chars)
  > You are an insurance rate extraction specialist. You read uploaded documents via MCP tools and produce a structured ExtractionPlanData JSON.

  > ## CRITICAL CONSTRAINTS
  > - NEVER invent rate values. Every value in column_assignments MUST trace to a cell read via MCP tools.
  > - NEVER hardcode Rate ID or Rat
- `human` (62 chars)
  > Analyze the uploaded documents and produce an extraction plan.

**Response:** 124 chars

**Tool calls requested:**
- `list_drift_alerts` — {}
- `get_workbook_metadata` — {'s3_key': 'e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx'}
- `list_skills` — {}

**Response preview:**
```
I'll start by loading all context in parallel — user preferences, drift alerts, past experiences, and the workbook metadata.
```

#### Round 2 — 08:05:32.731

**Model:** `us.anthropic.claude-sonnet-4-6`  |  **Messages sent:** 6

- `system` (10230 chars)
  > You are an insurance rate extraction specialist. You read uploaded documents via MCP tools and produce a structured ExtractionPlanData JSON.

  > ## CRITICAL CONSTRAINTS
  > - NEVER invent rate values. Every value in column_assignments MUST trace to a cell read via MCP tools.
  > - NEVER hardcode Rate ID or Rat
- `human` (62 chars)
  > Analyze the uploaded documents and produce an extraction plan.
- `ai` (549 chars)
  > [{"type": "text", "text": "I'll start by loading all context in parallel \u2014 user preferences, drift alerts, past experiences, and the workbook metadata."}, {"type": "tool_use", "name": "list_drift_alerts", "input": {}, "id": "tooluse_pDSkULvxzEa7XMoLskU1ti"}, {"type": "tool_use", "name": "get_wo
- `tool` (33 chars)
  > No unresolved drift alerts found.
- `tool` (540 chars)
  > {"filename": "2024 Annuitization Mortality with Improvement.xlsx", "sheets": [{"name": "Input", "rows": 3, "cols": 3}, {"name": "Qx Table", "rows": 85, "cols": 165}, {"name": "Annuity_Due @1%", "rows": 88, "cols": 165}, {"name": "Annuity", "rows": 13, "cols": 165}, {"name": "PV@1%", "rows": 85, "col
- `tool` (723 chars)
  > [{"name": "attained-age-mapping", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "cfo-formats", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "declared-interest-rates", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "glwb-formats"

**Response:** 231 chars

**Tool calls requested:**
- `load_skill` — {'skill_name': 'mortality-improvement'}
- `read_data_from_excel` — {'s3_key': 'e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx', 'sheet_name': 'Base_Mortality_Rate', 'start_row': 1, 'end_row': 20}
- `read_data_from_excel` — {'s3_key': 'e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx', 'sheet_name': 'Mortality_Improvement_Scale', 'start_row': 1, 'end_row': 20}
- `read_data_from_excel` — {'s3_key': 'e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx', 'sheet_name': 'Input'}
- `search_past_experiences` — {'format_name': 'mortality-improvement'}

**Response preview:**
```
Good — no drift alerts, and I can see the workbook has 9 sheets. Two sheets look most relevant: `Base_Mortality_Rate` and `Mortality_Improvement_Scale`. I'll load the mortality-improvement skill and read the key sheets in parallel.
```

#### Round 3 — 08:05:54.905

**Model:** `us.anthropic.claude-sonnet-4-6`  |  **Messages sent:** 12

- `system` (10230 chars)
  > You are an insurance rate extraction specialist. You read uploaded documents via MCP tools and produce a structured ExtractionPlanData JSON.

  > ## CRITICAL CONSTRAINTS
  > - NEVER invent rate values. Every value in column_assignments MUST trace to a cell read via MCP tools.
  > - NEVER hardcode Rate ID or Rat
- `human` (62 chars)
  > Analyze the uploaded documents and produce an extraction plan.
- `ai` (549 chars)
  > [{"type": "text", "text": "I'll start by loading all context in parallel \u2014 user preferences, drift alerts, past experiences, and the workbook metadata."}, {"type": "tool_use", "name": "list_drift_alerts", "input": {}, "id": "tooluse_pDSkULvxzEa7XMoLskU1ti"}, {"type": "tool_use", "name": "get_wo
- `tool` (33 chars)
  > No unresolved drift alerts found.
- `tool` (540 chars)
  > {"filename": "2024 Annuitization Mortality with Improvement.xlsx", "sheets": [{"name": "Input", "rows": 3, "cols": 3}, {"name": "Qx Table", "rows": 85, "cols": 165}, {"name": "Annuity_Due @1%", "rows": 88, "cols": 165}, {"name": "Annuity", "rows": 13, "cols": 165}, {"name": "PV@1%", "rows": 85, "col
- `tool` (723 chars)
  > [{"name": "attained-age-mapping", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "cfo-formats", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "declared-interest-rates", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "glwb-formats"
- `ai` (1276 chars)
  > [{"type": "text", "text": "Good \u2014 no drift alerts, and I can see the workbook has 9 sheets. Two sheets look most relevant: `Base_Mortality_Rate` and `Mortality_Improvement_Scale`. I'll load the mortality-improvement skill and read the key sheets in parallel."}, {"type": "tool_use", "name": "loa
- `tool` (3058 chars)
  > # Mortality Improvement Format

  > Mortality improvement files generate age-duration rate tables by applying an
  > annual improvement scale to a base mortality table. The source is a multi-sheet
  > Excel workbook; the output is a large grid covering all issue ages and durations.

  > ## Source Workbook Layout

  > T
- `tool` (2574 chars)
  > [{"Base Mortality Rate Tables": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null}, {"Base Mortality Rate Tables": "2012IAMF.fac", "col_1": null, "col_2": null, "col_3": null, "col_4": "2012IAMF.fac", "col_5": null, "col_6": null}, {"Base Mortality Rate T
- `tool` (1264 chars)
  > [{"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "Improvement_ProjectionScaleG2.fac", "col_1": null, "col_2": null}, {"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "AttainedAge", "col_1": "Male", "col_2": "Female"}, {
- `tool` (122 chars)
  > [{"col_0": null, "col_1": "Issue Year:", "col_2": 2027}, {"col_0": null, "col_1": "Mortality Improvement", "col_2": "On"}]
- `tool` (83 chars)
  > No prior corrections found for 'mortality-improvement'. Proceed with current skill.

**Response:** 269 chars

**Tool calls requested:**
- `read_data_from_excel` — {'s3_key': 'e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx', 'sheet_name': 'Qx Table', 'start_row': 1, 'end_row': 5}

**Response preview:**
```
Excellent! The skill matches perfectly and the data is confirmed. The `Input` sheet shows **issue_year = 2027** and **Mortality Improvement = On**. Let me also read the `Qx Table` sheet to understand the computed output structure, and confirm the derived table layouts.
```

#### Round 4 — 08:06:06.197

**Model:** `us.anthropic.claude-sonnet-4-6`  |  **Messages sent:** 14

- `system` (10230 chars)
  > You are an insurance rate extraction specialist. You read uploaded documents via MCP tools and produce a structured ExtractionPlanData JSON.

  > ## CRITICAL CONSTRAINTS
  > - NEVER invent rate values. Every value in column_assignments MUST trace to a cell read via MCP tools.
  > - NEVER hardcode Rate ID or Rat
- `human` (62 chars)
  > Analyze the uploaded documents and produce an extraction plan.
- `ai` (549 chars)
  > [{"type": "text", "text": "I'll start by loading all context in parallel \u2014 user preferences, drift alerts, past experiences, and the workbook metadata."}, {"type": "tool_use", "name": "list_drift_alerts", "input": {}, "id": "tooluse_pDSkULvxzEa7XMoLskU1ti"}, {"type": "tool_use", "name": "get_wo
- `tool` (33 chars)
  > No unresolved drift alerts found.
- `tool` (540 chars)
  > {"filename": "2024 Annuitization Mortality with Improvement.xlsx", "sheets": [{"name": "Input", "rows": 3, "cols": 3}, {"name": "Qx Table", "rows": 85, "cols": 165}, {"name": "Annuity_Due @1%", "rows": 88, "cols": 165}, {"name": "Annuity", "rows": 13, "cols": 165}, {"name": "PV@1%", "rows": 85, "col
- `tool` (723 chars)
  > [{"name": "attained-age-mapping", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "cfo-formats", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "declared-interest-rates", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "glwb-formats"
- `ai` (1276 chars)
  > [{"type": "text", "text": "Good \u2014 no drift alerts, and I can see the workbook has 9 sheets. Two sheets look most relevant: `Base_Mortality_Rate` and `Mortality_Improvement_Scale`. I'll load the mortality-improvement skill and read the key sheets in parallel."}, {"type": "tool_use", "name": "loa
- `tool` (3058 chars)
  > # Mortality Improvement Format

  > Mortality improvement files generate age-duration rate tables by applying an
  > annual improvement scale to a base mortality table. The source is a multi-sheet
  > Excel workbook; the output is a large grid covering all issue ages and durations.

  > ## Source Workbook Layout

  > T
- `tool` (2574 chars)
  > [{"Base Mortality Rate Tables": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null}, {"Base Mortality Rate Tables": "2012IAMF.fac", "col_1": null, "col_2": null, "col_3": null, "col_4": "2012IAMF.fac", "col_5": null, "col_6": null}, {"Base Mortality Rate T
- `tool` (1264 chars)
  > [{"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "Improvement_ProjectionScaleG2.fac", "col_1": null, "col_2": null}, {"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "AttainedAge", "col_1": "Male", "col_2": "Female"}, {
- `tool` (122 chars)
  > [{"col_0": null, "col_1": "Issue Year:", "col_2": 2027}, {"col_0": null, "col_1": "Mortality Improvement", "col_2": "On"}]
- `tool` (83 chars)
  > No prior corrections found for 'mortality-improvement'. Proceed with current skill.
- `ai` (542 chars)
  > [{"type": "text", "text": "Excellent! The skill matches perfectly and the data is confirmed. The `Input` sheet shows **issue_year = 2027** and **Mortality Improvement = On**. Let me also read the `Qx Table` sheet to understand the computed output structure, and confirm the derived table layouts."}, 
- `tool` (15503 chars)
  > [{"Mortality Rates by Issue Age / Projection Year": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null, "col_7": null, "col_8": null, "col_9": null, "col_10": 0.0020253894318713554, "col_11": 2.0253894318713552, "col_12": null, "col_13": null, "col_14": nu

**Response:** 124 chars

**Tool calls requested:**
- `renderSummaryCard` — {'doc_name': '2024 Annuitization Mortality with Improvement.xlsx', 'page_count': 9, 'table_count': 2, 'rate_types': ['Annuitization Mortality (Base)', 'Mortality Improvement Scale'], 'confidence_score

**Response preview:**
```
All data is confirmed. Now I have everything needed. Let me render the UI cards and batch the required clarifying questions.
```

#### Round 5 — 08:06:11.591

**Model:** `us.anthropic.claude-sonnet-4-6`  |  **Messages sent:** 16

- `system` (10230 chars)
  > You are an insurance rate extraction specialist. You read uploaded documents via MCP tools and produce a structured ExtractionPlanData JSON.

  > ## CRITICAL CONSTRAINTS
  > - NEVER invent rate values. Every value in column_assignments MUST trace to a cell read via MCP tools.
  > - NEVER hardcode Rate ID or Rat
- `human` (62 chars)
  > Analyze the uploaded documents and produce an extraction plan.
- `ai` (549 chars)
  > [{"type": "text", "text": "I'll start by loading all context in parallel \u2014 user preferences, drift alerts, past experiences, and the workbook metadata."}, {"type": "tool_use", "name": "list_drift_alerts", "input": {}, "id": "tooluse_pDSkULvxzEa7XMoLskU1ti"}, {"type": "tool_use", "name": "get_wo
- `tool` (33 chars)
  > No unresolved drift alerts found.
- `tool` (540 chars)
  > {"filename": "2024 Annuitization Mortality with Improvement.xlsx", "sheets": [{"name": "Input", "rows": 3, "cols": 3}, {"name": "Qx Table", "rows": 85, "cols": 165}, {"name": "Annuity_Due @1%", "rows": 88, "cols": 165}, {"name": "Annuity", "rows": 13, "cols": 165}, {"name": "PV@1%", "rows": 85, "col
- `tool` (723 chars)
  > [{"name": "attained-age-mapping", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "cfo-formats", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "declared-interest-rates", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "glwb-formats"
- `ai` (1276 chars)
  > [{"type": "text", "text": "Good \u2014 no drift alerts, and I can see the workbook has 9 sheets. Two sheets look most relevant: `Base_Mortality_Rate` and `Mortality_Improvement_Scale`. I'll load the mortality-improvement skill and read the key sheets in parallel."}, {"type": "tool_use", "name": "loa
- `tool` (3058 chars)
  > # Mortality Improvement Format

  > Mortality improvement files generate age-duration rate tables by applying an
  > annual improvement scale to a base mortality table. The source is a multi-sheet
  > Excel workbook; the output is a large grid covering all issue ages and durations.

  > ## Source Workbook Layout

  > T
- `tool` (2574 chars)
  > [{"Base Mortality Rate Tables": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null}, {"Base Mortality Rate Tables": "2012IAMF.fac", "col_1": null, "col_2": null, "col_3": null, "col_4": "2012IAMF.fac", "col_5": null, "col_6": null}, {"Base Mortality Rate T
- `tool` (1264 chars)
  > [{"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "Improvement_ProjectionScaleG2.fac", "col_1": null, "col_2": null}, {"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "AttainedAge", "col_1": "Male", "col_2": "Female"}, {
- `tool` (122 chars)
  > [{"col_0": null, "col_1": "Issue Year:", "col_2": 2027}, {"col_0": null, "col_1": "Mortality Improvement", "col_2": "On"}]
- `tool` (83 chars)
  > No prior corrections found for 'mortality-improvement'. Proceed with current skill.
- `ai` (542 chars)
  > [{"type": "text", "text": "Excellent! The skill matches perfectly and the data is confirmed. The `Input` sheet shows **issue_year = 2027** and **Mortality Improvement = On**. Let me also read the `Qx Table` sheet to understand the computed output structure, and confirm the derived table layouts."}, 
- `tool` (15503 chars)
  > [{"Mortality Rates by Issue Age / Projection Year": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null, "col_7": null, "col_8": null, "col_9": null, "col_10": 0.0020253894318713554, "col_11": 2.0253894318713552, "col_12": null, "col_13": null, "col_14": nu
- `ai` (462 chars)
  > [{"type": "text", "text": "All data is confirmed. Now I have everything needed. Let me render the UI cards and batch the required clarifying questions."}, {"type": "tool_use", "name": "renderSummaryCard", "input": {"doc_name": "2024 Annuitization Mortality with Improvement.xlsx", "page_count": 9, "t
- `tool` (20 chars)
  > renderSummaryCard:ok

**Response:** 0 chars

**Tool calls requested:**
- `renderExtractionPlan` — {'total_tables': 2, 'tables': [{'table_id': '0', 'rate_type': 'Annuitization Mortality (Base) — TBD by user', 'sheet_name': 'Base_Mortality_Rate', 'column_mappings': {'col_0 (Base Mortality Rate Table

#### Round 6 — 08:06:17.582

**Model:** `us.anthropic.claude-sonnet-4-6`  |  **Messages sent:** 18

- `system` (10230 chars)
  > You are an insurance rate extraction specialist. You read uploaded documents via MCP tools and produce a structured ExtractionPlanData JSON.

  > ## CRITICAL CONSTRAINTS
  > - NEVER invent rate values. Every value in column_assignments MUST trace to a cell read via MCP tools.
  > - NEVER hardcode Rate ID or Rat
- `human` (62 chars)
  > Analyze the uploaded documents and produce an extraction plan.
- `ai` (549 chars)
  > [{"type": "text", "text": "I'll start by loading all context in parallel \u2014 user preferences, drift alerts, past experiences, and the workbook metadata."}, {"type": "tool_use", "name": "list_drift_alerts", "input": {}, "id": "tooluse_pDSkULvxzEa7XMoLskU1ti"}, {"type": "tool_use", "name": "get_wo
- `tool` (33 chars)
  > No unresolved drift alerts found.
- `tool` (540 chars)
  > {"filename": "2024 Annuitization Mortality with Improvement.xlsx", "sheets": [{"name": "Input", "rows": 3, "cols": 3}, {"name": "Qx Table", "rows": 85, "cols": 165}, {"name": "Annuity_Due @1%", "rows": 88, "cols": 165}, {"name": "Annuity", "rows": 13, "cols": 165}, {"name": "PV@1%", "rows": 85, "col
- `tool` (723 chars)
  > [{"name": "attained-age-mapping", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "cfo-formats", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "declared-interest-rates", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "glwb-formats"
- `ai` (1276 chars)
  > [{"type": "text", "text": "Good \u2014 no drift alerts, and I can see the workbook has 9 sheets. Two sheets look most relevant: `Base_Mortality_Rate` and `Mortality_Improvement_Scale`. I'll load the mortality-improvement skill and read the key sheets in parallel."}, {"type": "tool_use", "name": "loa
- `tool` (3058 chars)
  > # Mortality Improvement Format

  > Mortality improvement files generate age-duration rate tables by applying an
  > annual improvement scale to a base mortality table. The source is a multi-sheet
  > Excel workbook; the output is a large grid covering all issue ages and durations.

  > ## Source Workbook Layout

  > T
- `tool` (2574 chars)
  > [{"Base Mortality Rate Tables": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null}, {"Base Mortality Rate Tables": "2012IAMF.fac", "col_1": null, "col_2": null, "col_3": null, "col_4": "2012IAMF.fac", "col_5": null, "col_6": null}, {"Base Mortality Rate T
- `tool` (1264 chars)
  > [{"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "Improvement_ProjectionScaleG2.fac", "col_1": null, "col_2": null}, {"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "AttainedAge", "col_1": "Male", "col_2": "Female"}, {
- `tool` (122 chars)
  > [{"col_0": null, "col_1": "Issue Year:", "col_2": 2027}, {"col_0": null, "col_1": "Mortality Improvement", "col_2": "On"}]
- `tool` (83 chars)
  > No prior corrections found for 'mortality-improvement'. Proceed with current skill.
- `ai` (542 chars)
  > [{"type": "text", "text": "Excellent! The skill matches perfectly and the data is confirmed. The `Input` sheet shows **issue_year = 2027** and **Mortality Improvement = On**. Let me also read the `Qx Table` sheet to understand the computed output structure, and confirm the derived table layouts."}, 
- `tool` (15503 chars)
  > [{"Mortality Rates by Issue Age / Projection Year": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null, "col_7": null, "col_8": null, "col_9": null, "col_10": 0.0020253894318713554, "col_11": 2.0253894318713552, "col_12": null, "col_13": null, "col_14": nu
- `ai` (462 chars)
  > [{"type": "text", "text": "All data is confirmed. Now I have everything needed. Let me render the UI cards and batch the required clarifying questions."}, {"type": "tool_use", "name": "renderSummaryCard", "input": {"doc_name": "2024 Annuitization Mortality with Improvement.xlsx", "page_count": 9, "t
- `tool` (20 chars)
  > renderSummaryCard:ok
- `ai` (739 chars)
  > [{"type": "tool_use", "name": "renderExtractionPlan", "input": {"total_tables": 2, "tables": [{"table_id": "0", "rate_type": "Annuitization Mortality (Base) \u2014 TBD by user", "sheet_name": "Base_Mortality_Rate", "column_mappings": {"col_0 (Base Mortality Rate Tables)": "Age (Male)", "col_1": "Rat
- `tool` (23 chars)
  > renderExtractionPlan:ok

**Response:** 0 chars

**Tool calls requested:**
- `ask_clarifying_questions` — {'questions': ['What Rate ID should be assigned to the output rows generated from this workbook (e.g., a specific policy form code or rate table ID)? The skill requires this to be user-defined and nev

### HITL: `clarifyQuestions`

- **Time:** 08:06:26.790
- **Auto-response:** `{"answers": {}}`

---

## Node: `plan_clarification_hitl_node`

**Phase on exit:** `plan_ready`

### State Output

```json
{
  "pending_clarification_answers": {},
  "pending_clarification_questions": null
}
```

---

## Node: `plan_generation_node`

**Phase on exit:** `plan_ready`

### State Output

```json
{
  "phase": "plan_ready",
  "extraction_plan": {
    "tables": [
      {
        "table_id": 0,
        "doc_id": "excel:2024 Annuitization Mortality with Improvement.xlsx",
        "rate_type": "Annuitization Mortality",
        "format_name": "mortality-improvement",
        "sheet_name": "Base_Mortality_Rate",
        "column_assignments": {
          "0": "Age",
          "1": "Rate",
          "4": "Age",
          "5": "Rate"
        },
        "confidence": 0.88,
        "needs_clarification": false
      },
      {
        "table_id": 1,
        "doc_id": "excel:2024 Annuitization Mortality with Improvement.xlsx",
        "rate_type": "Annuitization Mortality",
        "format_name": "mortality-improvement",
        "sheet_name": "Mortality_Improvement_Scale",
        "column_assignments": {
          "0": "Age",
          "1": "Improvement_Scale_Male",
          "2": "Improvement_Scale_Female"
        },
        "confidence": 0.9,
        "needs_clarification": false
      },
      {
        "table_id": 2,
        "doc_id": "excel:2024 Annuitization Mortality with Improvement.xlsx",
        "rate_type": "Annuitization Mortality",
        "format_name": "mortality-improvement",
        "sheet_name": "Qx Table",
        "column_assignments": {
          "0": "Duration",
          "1": "Rate_Male_Age40",
          "2": "Rate_Male_Age41",
          "3": "Rate_Male_Age42",
          "4": "Rate_Male_Age43",
          "5": "Rate_Male_Age44",
          "6": "Rate_Male_Age45",
          "7": "Rate_Male_Age46",
          "8": "Rate_Male_Age47",
          "9": "Rate_Male_Age48",
          "10": "Rate_Male_Age49",
          "11": "Rate_Male_Age50",
          "12": "Rate_Male_Age51",
          "13": "Rate_Male_Age52",
          "14": "Rate_Male_Age53",
          "15": "Rate_Male_Age54",
          "16": "Rate_Male_Age55",
          "17": "Rate_Male_Age56",
          "18": "Rate_Male_Age57",
          "19": "Rate_Male_Age58",
          "20": "Rate_Male_Age59",
          "21": "Rate_Male_Age60",
          "22": "Rate_Male_Age61",
          "23": "Rate_Male_Age62",
          "24": "Rate_Male_Age63",
          "25": "Rate_Male_Age64",
          "26": "Rate_Male_Age65",
          "27": "Rate_Male_Age66",
          "28": "Rate_Male_Age67",
          "29": "Rate_Male_Age68",
          "30": "Rate_Male_Age69",
          "31": "Rate_Male_Age70",
          "32": "Rate_Male_Age71",
          "33": "Rate_Male_Age72",
          "34": "Rate_Male_Age73",
          "35": "Rate_Male_Age74",
          "36": "Rate_Male_Age75",
          "37": "Rate_Male_Age76",
          "38": "Rate_Male_Age77",
          "39": "Rate_Male_Age78",
          "40": "Rate_Male_Age79",
          "41": "Rate_Male_Age80",
          "42": "Rate_Male_Age81",
          "43": "Rate_Male_Age82",
          "44": "Rate_Male_Age83",
          "45": "Rate_Male_Age84",
          "46": "Rate_Male_Age85",
          "47": "Rate_Male_Age86",
          "48": "Rate_Male_Age87",
          "49": "Rate_Male_Age88",
          "50": "Rate_Male_Age89",
          "51": "Rate_Male_Age90",
          "52": "Rate_Male_Age91",
          "53": "Rate_Male_Age92",
          "54": "Rate_Male_Age93",
          "55": "Rate_Male_Age94",
          "56": "Rate_Male_Age95",
          "57": "Rate_Male_Age96",
          "58": "Rate_Male_Age97",
          "59": "Rate_Male_Age98",
          "60": "Rate_Male_Age99",
          "61": "Rate_Male_Age100",
          "62": "Rate_Male_Age101",
          "63": "Rate_Male_Age102",
          "64": "Rate_Male_Age103",
          "65": "Rate_Male_Age104",
          "66": "Rate_Male_Age105",
          "67": "Rate_Male_Age106",
          "68": "Rate_Male_Age107",
          "69": "Rate_Male_Age108",
          "70": "Rate_Male_Age109",
          "71": "Rate_Male_Age110",
          "72": "Rate_Male_Age111",
          "73": "Rate_Male_Age112",
          "74": "Rate_Male_Age113",
          "75": "Rate_Male_Age114",
          "76": "Rate_Male_Age115",
          "77": "Rate_Male_Age116",
          "78": "Rate_Male_Age117",
          "79": "Rate_Male_Age118",
          "80": "Rate_Male_Age119",
          "81": "Rate_Male_Age120",
          "83": "Duration",
          "84": "Rate_Female_Age40",
          "85": "Rate_Female_Age41",
          "86": "Rate_Female_Age42",
          "87": "Rate_Female_Age43",
          "88": "Rate_Female_Age44",
          "89": "Rate_Female_Age45",
          "90": "Rate_Female_Age46",
          "91": "Rate_Female_Age47",
          "92": "Rate_Female_Age48",
          "93": "Rate_Female_Age49",
          "94": "Rate_Female_Age50",
          "95": "Rate_Female_Age51",
          "96": "Rate_Female_Age52",
          "97": "Rate_Female_Age53",
          "98": "Rate_Female_Age54",
          "99": "Rate_Female_Age55",
          "100": "Rate_Female_Age56",
          "101": "Rate_Female_Age57",
          "102": "Rate_Female_Age58",
          "103": "Rate_Female_Age59",
          "104": "Rate_Female_Age60",
          "105": "Rate_Female_Age61",
          "106": "Rate_Female_Age62",
          "107": "Rate_Female_Age63",
          "108": "Rate_Female_Age64",
          "109": "Rate_Female_Age65",
          "110": "Rate_Female_Age66",
          "111": "Rate_Female_Age67",
          "112": "Rate_Female_Age68",
          "113": "Rate_Female_Age69",
          "114": "Rate_Female_Age70",
          "115": "Rate_Female_Age71",
          "116": "Rate_Female_Age72",
          "117": "Rate_Female_Age73",
          "118": "Rate_Female_Age74",
          "119": "Rate_Female_Age75",
          "120": "Rate_Female_Age76",
          "121": "Rate_Female_Age77",
          "122": "Rate_Female_Age78",
          "123": "Rate_Female_Age79",
          "124": "Rate_Female_Age80",
          "125": "Rate_Female_Age81",
          "126": "Rate_Female_Age82",
          "127": "Rate_Female_Age83",
          "128": "Rate_Female_Age84",
          "129": "Rate_Female_Age85",
          "130": "Rate_Female_Age86",
          "131": "Rate_Female_Age87",
          "132": "Rate_Female_Age88",
          "133": "Rate_Female_Age89",
          "134": "Rate_Female_Age90",
          "135": "Rate_Female_Age91",
          "136": "Rate_Female_Age92",
          "137": "Rate_Female_Age93",
          "138": "Rate_Female_Age94",
          "139": "Rate_Female_Age95",
          "140": "Rate_Female_Age96",
          "141": "Rate_Female_Age97",
          "142": "Rate_Female_Age98",
          "143": "Rate_Female_Age99",
          "144": "Rate_Female_Age100",
          "145": "Rate_Female_Age101",
          "146": "Rate_Female_Age102",
          "147": "Rate_Female_Age103",
          "148": "Rate_Female_Age104",
          "149": "Rate_Female_Age105",
          "150": "Rate_Female_Age106",
          "151": "Rate_Female_Age107",
          "152": "Rate_Female_Age108",
          "153": "Rate_Female_Age109",
          "154": "Rate_Female_Age110",
          "155": "Rate_Female_Age111",
          "156": "Rate_Female_Age112",
          "157": "Rate_Female_Age113",
          "158": "Rate_Female_Age114",
          "159": "Rate_Female_Age115",
          "160": "Rate_Female_Age116",
          "161": "Rate_Female_Age117",
          "162": "Rate_Female_Age118",
          "163": "Rate_Female_Age119"
        },
        "confidence": 0.82,
        "needs_clarification": true
      }
    ],
    "join_rules": [
      {
        "source_doc_id": "excel:2024 Annuitization Mortality with Improvement.xlsx",
        "source_table_id": 0,
        "factor_doc_id": "excel:2024 Annuitization Mortality with Improvement.xlsx",
        "factor_table_id": 1,
        "join_key": "Age",
        "operation": "multiply",
        "factor_doc_type": "excel",
        "factor_sheet_name": null
      }
    ],
    "unknowns": [
      {
        "question": "What Rate ID should be assigned to the Male and Female Annuitization Mortality output rows? The skill explicitly requires this to be user-defined."
      },
      {
        "question": "What Rate Type segment code should be used for the output rows (e.g., a product or segment code)? The skill prohibits hardcoding this value."
      },
      {
        "question": "The Qx Table sheet is a pre-computed 165-column matrix (Issue Age 40–120, both genders side-by-side, 80 duration rows). Should the extraction target this computed output sheet directly, or should only the Base_Mortality_Rate and Mortality_Improvement_Scale source sheets be used to drive the LifePRO rate build?"
      },
      {
        "question": "The Input sheet confirms Issue Year = 2027 and Improvement = On. The base calibration year is 2012 (per skill). Should the output file be named '2027_Age Duration.xlsx' with sheet '2027_Age Duration', or does your naming convention differ?"
      }
    ],
    "summary_card": {
      "source_files": [
        "2024 Annuitization Mortality with Improvement.xlsx"
      ],
      "table_count": 3,
      "rate_types": [
        "Annuitization Mortality - Male",
        "Annuitization Mortality - Female"
      ],
      "confidence_score": 0.82
    },
    "pending_correction": null
  },
  "pending_clarification_answers": null
}
```

### MCP Tool Calls

#### `list_drift_alerts` — 08:06:36.179

**Input:**
```json
{}
```
**Output (OK):**
```
"No unresolved drift alerts found."
```

#### `get_workbook_metadata` — 08:06:39.445

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx"}
```
**Output (OK):**
```
[{"type": "text", "text": "{\"filename\":\"2024 Annuitization Mortality with Improvement.xlsx\",\"sheets\":[{\"name\":\"Input\",\"rows\":3,\"cols\":3},{\"name\":\"Qx Table\",\"rows\":85,\"cols\":165},{\"name\":\"Annuity_Due @1%\",\"rows\":88,\"cols\":165},{\"name\":\"Annuity\",\"rows\":13,\"cols\":165},{\"name\":\"PV@1%\",\"rows\":85,\"cols\":165},{\"name\":\"NPV@1\",\"rows\":85,\"cols\":165},{\"name\":\"Cumulative_Mort_Imp_Scale\",\"rows\":85,\"cols\":165},{\"name\":\"Base_Mortality_Rate\",\"rows\":127,\"cols\":7},{\"name\":\"Mortality_Improvement_Scale\",\"rows\":126,\"cols\":3}]}", "id": "lc_3b1c583e-09f4-4e8b-a878-ebdd3d5cd6c7"}]
```

#### `search_past_experiences` — 08:06:43.649

**Input:**
```json
{"format_name": "mortality-improvement"}
```
**Output (OK):**
```
"No prior corrections found for 'mortality-improvement'. Proceed with current skill."
```

#### `read_data_from_excel` — 08:06:52.200

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx", "sheet_name": "Input"}
```
**Output (OK):**
```
[{"type": "text", "text": "[{\"col_0\":null,\"col_1\":\"Issue Year:\",\"col_2\":2027},{\"col_0\":null,\"col_1\":\"Mortality Improvement\",\"col_2\":\"On\"}]", "id": "lc_a405c886-a7c0-4dba-86b8-beade2fe46a1"}]
```

#### `read_data_from_excel` — 08:06:56.484

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx", "sheet_name": "Base_Mortality_Rate", "start_row": 1, "end_row": 20}
```
**Output (OK):**
```
[{"type": "text", "text": "[{\"Base Mortality Rate Tables\":null,\"col_1\":null,\"col_2\":null,\"col_3\":null,\"col_4\":null,\"col_5\":null,\"col_6\":null},{\"Base Mortality Rate Tables\":\"2012IAMF.fac\",\"col_1\":null,\"col_2\":null,\"col_3\":null,\"col_4\":\"2012IAMF.fac\",\"col_5\":null,\"col_6\":null},{\"Base Mortality Rate Tables\":null,\"col_1\":null,\"col_2\":null,\"col_3\":null,\"col_4\":null,\"col_5\":null,\"col_6\":null},{\"Base Mortality Rate Tables\":\"Gender:\",\"col_1\":\"Male\",\"col_2\":null,\"col_3\":null,\"col_4\":\"Gender:\",\"col_5\":\"Female\",\"col_6\":null},{\"Base Mortality Rate Tables\":\"Age[x]\",\"col_1\":\"q x+0\",\"col_2\":\"Age x+0\",\"col_3\":null,\"col_4\":\"Age[x]\",\"col_5\":\"q x+0\",\"col_6\":\"Age x+0\"},{\"Base Mortality Rate Tables\":0,\"col_1\":0.001783,\"col_2\":0,\"col_3\":null,\"col_4\":0,\"col_5\":0.001801,\"col_6\":0},{\"Base Mortality Rate Tables\":1,\"col_1\":0.000446,\"col_2\":1,\"col_3\":null,\"col_4\":1,\"col_5\":0.00045,\"col_6\":1},{\"Base Mortality Rate Tables\":2,\"col_1\":0.000306,\"col_2\":2,\"col_3\":null,\"col_4\":2,\"col_5\":0.000287,\"col_6\":2},{\"Base Mortality Rate Tables\":3,\"col_1\":0.000254,\"col_2\":3,\"col_3\":null,\"col_4\":3,\"col_5\":0.000199,\"col_6\":3},{\"Base Mortality Rate Tables\":4,\"col_1\":0.000193,\"col_2\":4,\"col_3\":null,\"col_4\":4,\"col_5\":0.000152,\"col_6\":4},{\"Base Mortality Rate Tables\":5,\"col_1\":0.000186,\"col_2\":5,\"col_3\":null,\"col_4\":5,\"col_5\":0.000139,\"col_6\":5},{\"Base Mortality Rate Tables\":6,\"col_1\":0.000184,\"col_2\":6,\"col_3\":null,\"col_4\":6,\"col_5\":0.00013,\"col_6\":6},{\"Base Mortality Rate Tables\":7,\"col_1\":0.000177,\"col_2\":7,\"col_3\":null,\"col_4\":7,\"col_5\":0.000122,\"col_6\":7},{\"Base Mortality Rate Tables\":8,\"col_1\":0.000159,\"col_2\":8,\"col_3\":null,\"col_4\":8,\"col_5\":0.000105,\"col_6\":8},{\"Base Mortality Rate Tables\":9,\"col_1\":0.000143,\"col_2\":9,\"col_3\":null,\"col_4\":9,\"col_5\":0.000098,\"col_6\":9},{\"Base Mo
... [681 chars truncated]
```

#### `read_data_from_excel` — 08:07:00.680

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx", "sheet_name": "Mortality_Improvement_Scale", "start_row": 1, "end_row": 20}
```
**Output (OK):**
```
[{"type": "text", "text": "[{\"Mortality Improvement\":null,\"col_1\":null,\"col_2\":null},{\"Mortality Improvement\":\"Improvement_ProjectionScaleG2.fac\",\"col_1\":null,\"col_2\":null},{\"Mortality Improvement\":null,\"col_1\":null,\"col_2\":null},{\"Mortality Improvement\":\"AttainedAge\",\"col_1\":\"Male\",\"col_2\":\"Female\"},{\"Mortality Improvement\":0,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":1,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":2,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":3,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":4,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":5,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":6,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":7,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":8,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":9,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":10,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":11,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":12,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":13,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":14,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":15,\"col_1\":0.01,\"col_2\":0.01}]", "id": "lc_df13d7dd-44d2-4b3d-887f-e04e58c8bee7"}]
```

#### `read_data_from_excel` — 08:07:10.620

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx", "sheet_name": "Qx Table", "start_row": 1, "end_row": 5}
```
**Output (OK):**
```
[{"type": "text", "text": "[{\"Mortality Rates by Issue Age / Projection Year\":null,\"col_1\":null,\"col_2\":null,\"col_3\":null,\"col_4\":null,\"col_5\":null,\"col_6\":null,\"col_7\":null,\"col_8\":null,\"col_9\":null,\"col_10\":0.0020253894318713554,\"col_11\":2.0253894318713552,\"col_12\":null,\"col_13\":null,\"col_14\":null,\"col_15\":null,\"col_16\":null,\"col_17\":null,\"col_18\":null,\"col_19\":null,\"col_20\":null,\"col_21\":null,\"col_22\":null,\"col_23\":null,\"col_24\":null,\"col_25\":null,\"col_26\":null,\"col_27\":null,\"col_28\":null,\"col_29\":null,\"col_30\":null,\"col_31\":null,\"col_32\":null,\"col_33\":null,\"col_34\":null,\"col_35\":null,\"col_36\":null,\"col_37\":null,\"col_38\":null,\"col_39\":null,\"col_40\":null,\"col_41\":null,\"col_42\":null,\"col_43\":null,\"col_44\":null,\"col_45\":null,\"col_46\":null,\"col_47\":null,\"col_48\":null,\"col_49\":null,\"col_50\":null,\"col_51\":null,\"col_52\":null,\"col_53\":null,\"col_54\":null,\"col_55\":null,\"col_56\":null,\"col_57\":null,\"col_58\":null,\"col_59\":null,\"col_60\":null,\"col_61\":null,\"col_62\":null,\"col_63\":null,\"col_64\":null,\"col_65\":null,\"col_66\":null,\"col_67\":null,\"col_68\":null,\"col_69\":null,\"col_70\":null,\"col_71\":null,\"col_72\":null,\"col_73\":null,\"col_74\":null,\"col_75\":null,\"col_76\":null,\"col_77\":null,\"col_78\":null,\"col_79\":null,\"col_80\":null,\"col_81\":null,\"col_82\":null,\"col_83\":null,\"col_84\":null,\"col_85\":null,\"col_86\":null,\"col_87\":null,\"col_88\":null,\"col_89\":null,\"col_90\":null,\"col_91\":null,\"col_92\":null,\"col_93\":null,\"col_94\":null,\"col_95\":null,\"col_96\":null,\"col_97\":null,\"col_98\":null,\"col_99\":null,\"col_100\":null,\"col_101\":null,\"col_102\":null,\"col_103\":null,\"col_104\":null,\"col_105\":null,\"col_106\":null,\"col_107\":null,\"col_108\":null,\"col_109\":null,\"col_110\":null,\"col_111\":null,\"col_112\":null,\"col_113\":null,\"col_114\":null,\"col_115\":null,\"col_116\":null,\"col_117\":null,\"c
... [13599 chars truncated]
```

#### `read_data_from_excel` — 08:07:15.228

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx", "sheet_name": "Cumulative_Mort_Imp_Scale", "start_row": 1, "end_row": 5}
```
**Output (OK):**
```
[{"type": "text", "text": "[{\"Cumulative Mortality Improvement Scale by Issue Age / Projection Year\":null,\"col_1\":null,\"col_2\":null,\"col_3\":null,\"col_4\":null,\"col_5\":null,\"col_6\":null,\"col_7\":null,\"col_8\":null,\"col_9\":null,\"col_10\":null,\"col_11\":null,\"col_12\":null,\"col_13\":null,\"col_14\":null,\"col_15\":null,\"col_16\":null,\"col_17\":null,\"col_18\":null,\"col_19\":null,\"col_20\":null,\"col_21\":null,\"col_22\":null,\"col_23\":null,\"col_24\":null,\"col_25\":null,\"col_26\":null,\"col_27\":null,\"col_28\":null,\"col_29\":null,\"col_30\":null,\"col_31\":null,\"col_32\":null,\"col_33\":null,\"col_34\":null,\"col_35\":null,\"col_36\":null,\"col_37\":null,\"col_38\":null,\"col_39\":null,\"col_40\":null,\"col_41\":null,\"col_42\":null,\"col_43\":null,\"col_44\":null,\"col_45\":null,\"col_46\":null,\"col_47\":null,\"col_48\":null,\"col_49\":null,\"col_50\":null,\"col_51\":null,\"col_52\":null,\"col_53\":null,\"col_54\":null,\"col_55\":null,\"col_56\":null,\"col_57\":null,\"col_58\":null,\"col_59\":null,\"col_60\":null,\"col_61\":null,\"col_62\":null,\"col_63\":null,\"col_64\":null,\"col_65\":null,\"col_66\":null,\"col_67\":null,\"col_68\":null,\"col_69\":null,\"col_70\":null,\"col_71\":null,\"col_72\":null,\"col_73\":null,\"col_74\":null,\"col_75\":null,\"col_76\":null,\"col_77\":null,\"col_78\":null,\"col_79\":null,\"col_80\":null,\"col_81\":null,\"col_82\":null,\"col_83\":null,\"col_84\":null,\"col_85\":null,\"col_86\":null,\"col_87\":null,\"col_88\":null,\"col_89\":null,\"col_90\":null,\"col_91\":null,\"col_92\":null,\"col_93\":null,\"col_94\":null,\"col_95\":null,\"col_96\":null,\"col_97\":null,\"col_98\":null,\"col_99\":null,\"col_100\":null,\"col_101\":null,\"col_102\":null,\"col_103\":null,\"col_104\":null,\"col_105\":null,\"col_106\":null,\"col_107\":null,\"col_108\":null,\"col_109\":null,\"col_110\":null,\"col_111\":null,\"col_112\":null,\"col_113\":null,\"col_114\":null,\"col_115\":null,\"col_116\":null,\"col_117\":null,\"col_118\"
... [13365 chars truncated]
```

### LLM Calls

#### Round 1 — 08:06:30.206

**Model:** `us.anthropic.claude-sonnet-4-6`  |  **Messages sent:** 3

- `system` (10230 chars)
  > You are an insurance rate extraction specialist. You read uploaded documents via MCP tools and produce a structured ExtractionPlanData JSON.

  > ## CRITICAL CONSTRAINTS
  > - NEVER invent rate values. Every value in column_assignments MUST trace to a cell read via MCP tools.
  > - NEVER hardcode Rate ID or Rat
- `human` (62 chars)
  > Analyze the uploaded documents and produce an extraction plan.
- `human` (67 chars)
  > No clarification was provided. Please proceed with your best guess.

**Response:** 126 chars

**Tool calls requested:**
- `list_drift_alerts` — {}
- `list_skills` — {}
- `get_workbook_metadata` — {'s3_key': 'e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx'}
- `search_past_experiences` — {'format_name': 'mortality-improvement'}

**Response preview:**
```
I'll systematically work through the execution sequence. Let me start by loading context and reading the document in parallel.
```

#### Round 2 — 08:06:46.880

**Model:** `us.anthropic.claude-sonnet-4-6`  |  **Messages sent:** 8

- `system` (10230 chars)
  > You are an insurance rate extraction specialist. You read uploaded documents via MCP tools and produce a structured ExtractionPlanData JSON.

  > ## CRITICAL CONSTRAINTS
  > - NEVER invent rate values. Every value in column_assignments MUST trace to a cell read via MCP tools.
  > - NEVER hardcode Rate ID or Rat
- `human` (62 chars)
  > Analyze the uploaded documents and produce an extraction plan.
- `human` (67 chars)
  > No clarification was provided. Please proceed with your best guess.
- `ai` (694 chars)
  > [{"type": "text", "text": "I'll systematically work through the execution sequence. Let me start by loading context and reading the document in parallel."}, {"type": "tool_use", "name": "list_drift_alerts", "input": {}, "id": "tooluse_mHX6paTiRljtRmavi8CnEY"}, {"type": "tool_use", "name": "list_skil
- `tool` (33 chars)
  > No unresolved drift alerts found.
- `tool` (723 chars)
  > [{"name": "attained-age-mapping", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "cfo-formats", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "declared-interest-rates", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "glwb-formats"
- `tool` (540 chars)
  > {"filename": "2024 Annuitization Mortality with Improvement.xlsx", "sheets": [{"name": "Input", "rows": 3, "cols": 3}, {"name": "Qx Table", "rows": 85, "cols": 165}, {"name": "Annuity_Due @1%", "rows": 88, "cols": 165}, {"name": "Annuity", "rows": 13, "cols": 165}, {"name": "PV@1%", "rows": 85, "col
- `tool` (83 chars)
  > No prior corrections found for 'mortality-improvement'. Proceed with current skill.

**Response:** 148 chars

**Tool calls requested:**
- `load_skill` — {'skill_name': 'mortality-improvement'}
- `read_data_from_excel` — {'s3_key': 'e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx', 'sheet_name': 'Input'}
- `read_data_from_excel` — {'s3_key': 'e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx', 'sheet_name': 'Base_Mortality_Rate', 'start_row': 1, 'end_row': 20}
- `read_data_from_excel` — {'s3_key': 'e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx', 'sheet_name': 'Mortality_Improvement_Scale', 'start_row': 1, 'end_row': 20}

**Response preview:**
```
Good — no drift alerts, and I've got the workbook structure. Now let me load the mortality-improvement skill and read the key sheets simultaneously.
```

#### Round 3 — 08:07:05.056

**Model:** `us.anthropic.claude-sonnet-4-6`  |  **Messages sent:** 13

- `system` (10230 chars)
  > You are an insurance rate extraction specialist. You read uploaded documents via MCP tools and produce a structured ExtractionPlanData JSON.

  > ## CRITICAL CONSTRAINTS
  > - NEVER invent rate values. Every value in column_assignments MUST trace to a cell read via MCP tools.
  > - NEVER hardcode Rate ID or Rat
- `human` (62 chars)
  > Analyze the uploaded documents and produce an extraction plan.
- `human` (67 chars)
  > No clarification was provided. Please proceed with your best guess.
- `ai` (694 chars)
  > [{"type": "text", "text": "I'll systematically work through the execution sequence. Let me start by loading context and reading the document in parallel."}, {"type": "tool_use", "name": "list_drift_alerts", "input": {}, "id": "tooluse_mHX6paTiRljtRmavi8CnEY"}, {"type": "tool_use", "name": "list_skil
- `tool` (33 chars)
  > No unresolved drift alerts found.
- `tool` (723 chars)
  > [{"name": "attained-age-mapping", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "cfo-formats", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "declared-interest-rates", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "glwb-formats"
- `tool` (540 chars)
  > {"filename": "2024 Annuitization Mortality with Improvement.xlsx", "sheets": [{"name": "Input", "rows": 3, "cols": 3}, {"name": "Qx Table", "rows": 85, "cols": 165}, {"name": "Annuity_Due @1%", "rows": 88, "cols": 165}, {"name": "Annuity", "rows": 13, "cols": 165}, {"name": "PV@1%", "rows": 85, "col
- `tool` (83 chars)
  > No prior corrections found for 'mortality-improvement'. Proceed with current skill.
- `ai` (1045 chars)
  > [{"type": "text", "text": "Good \u2014 no drift alerts, and I've got the workbook structure. Now let me load the mortality-improvement skill and read the key sheets simultaneously."}, {"type": "tool_use", "name": "load_skill", "input": {"skill_name": "mortality-improvement"}, "id": "tooluse_8buBJdVO
- `tool` (3058 chars)
  > # Mortality Improvement Format

  > Mortality improvement files generate age-duration rate tables by applying an
  > annual improvement scale to a base mortality table. The source is a multi-sheet
  > Excel workbook; the output is a large grid covering all issue ages and durations.

  > ## Source Workbook Layout

  > T
- `tool` (122 chars)
  > [{"col_0": null, "col_1": "Issue Year:", "col_2": 2027}, {"col_0": null, "col_1": "Mortality Improvement", "col_2": "On"}]
- `tool` (2574 chars)
  > [{"Base Mortality Rate Tables": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null}, {"Base Mortality Rate Tables": "2012IAMF.fac", "col_1": null, "col_2": null, "col_3": null, "col_4": "2012IAMF.fac", "col_5": null, "col_6": null}, {"Base Mortality Rate T
- `tool` (1264 chars)
  > [{"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "Improvement_ProjectionScaleG2.fac", "col_1": null, "col_2": null}, {"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "AttainedAge", "col_1": "Male", "col_2": "Female"}, {

**Response:** 170 chars

**Tool calls requested:**
- `read_data_from_excel` — {'s3_key': 'e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx', 'sheet_name': 'Qx Table', 'start_row': 1, 'end_row': 5}
- `read_data_from_excel` — {'s3_key': 'e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx', 'sheet_name': 'Cumulative_Mort_Imp_Scale', 'start_row': 1, 'end_row': 5}

**Response preview:**
```
Excellent! I now have a clear picture of all key sheets. Let me render the summary and extraction plan cards, and also read the `Qx Table` sheet to confirm its structure.
```

#### Round 4 — 08:07:19.919

**Model:** `us.anthropic.claude-sonnet-4-6`  |  **Messages sent:** 16

- `system` (10230 chars)
  > You are an insurance rate extraction specialist. You read uploaded documents via MCP tools and produce a structured ExtractionPlanData JSON.

  > ## CRITICAL CONSTRAINTS
  > - NEVER invent rate values. Every value in column_assignments MUST trace to a cell read via MCP tools.
  > - NEVER hardcode Rate ID or Rat
- `human` (62 chars)
  > Analyze the uploaded documents and produce an extraction plan.
- `human` (67 chars)
  > No clarification was provided. Please proceed with your best guess.
- `ai` (694 chars)
  > [{"type": "text", "text": "I'll systematically work through the execution sequence. Let me start by loading context and reading the document in parallel."}, {"type": "tool_use", "name": "list_drift_alerts", "input": {}, "id": "tooluse_mHX6paTiRljtRmavi8CnEY"}, {"type": "tool_use", "name": "list_skil
- `tool` (33 chars)
  > No unresolved drift alerts found.
- `tool` (723 chars)
  > [{"name": "attained-age-mapping", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "cfo-formats", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "declared-interest-rates", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "glwb-formats"
- `tool` (540 chars)
  > {"filename": "2024 Annuitization Mortality with Improvement.xlsx", "sheets": [{"name": "Input", "rows": 3, "cols": 3}, {"name": "Qx Table", "rows": 85, "cols": 165}, {"name": "Annuity_Due @1%", "rows": 88, "cols": 165}, {"name": "Annuity", "rows": 13, "cols": 165}, {"name": "PV@1%", "rows": 85, "col
- `tool` (83 chars)
  > No prior corrections found for 'mortality-improvement'. Proceed with current skill.
- `ai` (1045 chars)
  > [{"type": "text", "text": "Good \u2014 no drift alerts, and I've got the workbook structure. Now let me load the mortality-improvement skill and read the key sheets simultaneously."}, {"type": "tool_use", "name": "load_skill", "input": {"skill_name": "mortality-improvement"}, "id": "tooluse_8buBJdVO
- `tool` (3058 chars)
  > # Mortality Improvement Format

  > Mortality improvement files generate age-duration rate tables by applying an
  > annual improvement scale to a base mortality table. The source is a multi-sheet
  > Excel workbook; the output is a large grid covering all issue ages and durations.

  > ## Source Workbook Layout

  > T
- `tool` (122 chars)
  > [{"col_0": null, "col_1": "Issue Year:", "col_2": 2027}, {"col_0": null, "col_1": "Mortality Improvement", "col_2": "On"}]
- `tool` (2574 chars)
  > [{"Base Mortality Rate Tables": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null}, {"Base Mortality Rate Tables": "2012IAMF.fac", "col_1": null, "col_2": null, "col_3": null, "col_4": "2012IAMF.fac", "col_5": null, "col_6": null}, {"Base Mortality Rate T
- `tool` (1264 chars)
  > [{"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "Improvement_ProjectionScaleG2.fac", "col_1": null, "col_2": null}, {"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "AttainedAge", "col_1": "Male", "col_2": "Female"}, {
- `ai` (703 chars)
  > [{"type": "text", "text": "Excellent! I now have a clear picture of all key sheets. Let me render the summary and extraction plan cards, and also read the `Qx Table` sheet to confirm its structure."}, {"type": "tool_use", "name": "read_data_from_excel", "input": {"s3_key": "e2e-analysis-test/2024 An
- `tool` (15503 chars)
  > [{"Mortality Rates by Issue Age / Projection Year": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null, "col_7": null, "col_8": null, "col_9": null, "col_10": 0.0020253894318713554, "col_11": 2.0253894318713552, "col_12": null, "col_13": null, "col_14": nu
- `tool` (15269 chars)
  > [{"Cumulative Mortality Improvement Scale by Issue Age / Projection Year": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null, "col_7": null, "col_8": null, "col_9": null, "col_10": null, "col_11": null, "col_12": null, "col_13": null, "col_14": null, "col

**Response:** 80 chars

**Tool calls requested:**
- `renderSummaryCard` — {'doc_name': '2024 Annuitization Mortality with Improvement.xlsx', 'page_count': 1, 'table_count': 2, 'rate_types': ['Annuitization Mortality - Male', 'Annuitization Mortality - Female'], 'confidence_

**Response preview:**
```
I have a thorough understanding of the workbook. Now let me render the UI cards.
```

#### Round 5 — 08:07:24.343

**Model:** `us.anthropic.claude-sonnet-4-6`  |  **Messages sent:** 18

- `system` (10230 chars)
  > You are an insurance rate extraction specialist. You read uploaded documents via MCP tools and produce a structured ExtractionPlanData JSON.

  > ## CRITICAL CONSTRAINTS
  > - NEVER invent rate values. Every value in column_assignments MUST trace to a cell read via MCP tools.
  > - NEVER hardcode Rate ID or Rat
- `human` (62 chars)
  > Analyze the uploaded documents and produce an extraction plan.
- `human` (67 chars)
  > No clarification was provided. Please proceed with your best guess.
- `ai` (694 chars)
  > [{"type": "text", "text": "I'll systematically work through the execution sequence. Let me start by loading context and reading the document in parallel."}, {"type": "tool_use", "name": "list_drift_alerts", "input": {}, "id": "tooluse_mHX6paTiRljtRmavi8CnEY"}, {"type": "tool_use", "name": "list_skil
- `tool` (33 chars)
  > No unresolved drift alerts found.
- `tool` (723 chars)
  > [{"name": "attained-age-mapping", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "cfo-formats", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "declared-interest-rates", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "glwb-formats"
- `tool` (540 chars)
  > {"filename": "2024 Annuitization Mortality with Improvement.xlsx", "sheets": [{"name": "Input", "rows": 3, "cols": 3}, {"name": "Qx Table", "rows": 85, "cols": 165}, {"name": "Annuity_Due @1%", "rows": 88, "cols": 165}, {"name": "Annuity", "rows": 13, "cols": 165}, {"name": "PV@1%", "rows": 85, "col
- `tool` (83 chars)
  > No prior corrections found for 'mortality-improvement'. Proceed with current skill.
- `ai` (1045 chars)
  > [{"type": "text", "text": "Good \u2014 no drift alerts, and I've got the workbook structure. Now let me load the mortality-improvement skill and read the key sheets simultaneously."}, {"type": "tool_use", "name": "load_skill", "input": {"skill_name": "mortality-improvement"}, "id": "tooluse_8buBJdVO
- `tool` (3058 chars)
  > # Mortality Improvement Format

  > Mortality improvement files generate age-duration rate tables by applying an
  > annual improvement scale to a base mortality table. The source is a multi-sheet
  > Excel workbook; the output is a large grid covering all issue ages and durations.

  > ## Source Workbook Layout

  > T
- `tool` (122 chars)
  > [{"col_0": null, "col_1": "Issue Year:", "col_2": 2027}, {"col_0": null, "col_1": "Mortality Improvement", "col_2": "On"}]
- `tool` (2574 chars)
  > [{"Base Mortality Rate Tables": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null}, {"Base Mortality Rate Tables": "2012IAMF.fac", "col_1": null, "col_2": null, "col_3": null, "col_4": "2012IAMF.fac", "col_5": null, "col_6": null}, {"Base Mortality Rate T
- `tool` (1264 chars)
  > [{"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "Improvement_ProjectionScaleG2.fac", "col_1": null, "col_2": null}, {"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "AttainedAge", "col_1": "Male", "col_2": "Female"}, {
- `ai` (703 chars)
  > [{"type": "text", "text": "Excellent! I now have a clear picture of all key sheets. Let me render the summary and extraction plan cards, and also read the `Qx Table` sheet to confirm its structure."}, {"type": "tool_use", "name": "read_data_from_excel", "input": {"s3_key": "e2e-analysis-test/2024 An
- `tool` (15503 chars)
  > [{"Mortality Rates by Issue Age / Projection Year": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null, "col_7": null, "col_8": null, "col_9": null, "col_10": 0.0020253894318713554, "col_11": 2.0253894318713552, "col_12": null, "col_13": null, "col_14": nu
- `tool` (15269 chars)
  > [{"Cumulative Mortality Improvement Scale by Issue Age / Projection Year": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null, "col_7": null, "col_8": null, "col_9": null, "col_10": null, "col_11": null, "col_12": null, "col_13": null, "col_14": null, "col
- `ai` (423 chars)
  > [{"type": "text", "text": "I have a thorough understanding of the workbook. Now let me render the UI cards."}, {"type": "tool_use", "name": "renderSummaryCard", "input": {"doc_name": "2024 Annuitization Mortality with Improvement.xlsx", "page_count": 1, "table_count": 2, "rate_types": ["Annuitizatio
- `tool` (20 chars)
  > renderSummaryCard:ok

**Response:** 0 chars

**Tool calls requested:**
- `renderExtractionPlan` — {'tables': [{'table_id': '0', 'rate_type': 'Annuitization Mortality – Male (Improvement-Adjusted)', 'column_mappings': {'col_0 (Base_Mortality_Rate)': 'Age', 'col_1 (Base_Mortality_Rate)': 'Rate (Base

#### Round 6 — 08:07:32.994

**Model:** `us.anthropic.claude-sonnet-4-6`  |  **Messages sent:** 20

- `system` (10230 chars)
  > You are an insurance rate extraction specialist. You read uploaded documents via MCP tools and produce a structured ExtractionPlanData JSON.

  > ## CRITICAL CONSTRAINTS
  > - NEVER invent rate values. Every value in column_assignments MUST trace to a cell read via MCP tools.
  > - NEVER hardcode Rate ID or Rat
- `human` (62 chars)
  > Analyze the uploaded documents and produce an extraction plan.
- `human` (67 chars)
  > No clarification was provided. Please proceed with your best guess.
- `ai` (694 chars)
  > [{"type": "text", "text": "I'll systematically work through the execution sequence. Let me start by loading context and reading the document in parallel."}, {"type": "tool_use", "name": "list_drift_alerts", "input": {}, "id": "tooluse_mHX6paTiRljtRmavi8CnEY"}, {"type": "tool_use", "name": "list_skil
- `tool` (33 chars)
  > No unresolved drift alerts found.
- `tool` (723 chars)
  > [{"name": "attained-age-mapping", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "cfo-formats", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "declared-interest-rates", "trigger_patterns": "See skill file for trigger patterns."}, {"name": "glwb-formats"
- `tool` (540 chars)
  > {"filename": "2024 Annuitization Mortality with Improvement.xlsx", "sheets": [{"name": "Input", "rows": 3, "cols": 3}, {"name": "Qx Table", "rows": 85, "cols": 165}, {"name": "Annuity_Due @1%", "rows": 88, "cols": 165}, {"name": "Annuity", "rows": 13, "cols": 165}, {"name": "PV@1%", "rows": 85, "col
- `tool` (83 chars)
  > No prior corrections found for 'mortality-improvement'. Proceed with current skill.
- `ai` (1045 chars)
  > [{"type": "text", "text": "Good \u2014 no drift alerts, and I've got the workbook structure. Now let me load the mortality-improvement skill and read the key sheets simultaneously."}, {"type": "tool_use", "name": "load_skill", "input": {"skill_name": "mortality-improvement"}, "id": "tooluse_8buBJdVO
- `tool` (3058 chars)
  > # Mortality Improvement Format

  > Mortality improvement files generate age-duration rate tables by applying an
  > annual improvement scale to a base mortality table. The source is a multi-sheet
  > Excel workbook; the output is a large grid covering all issue ages and durations.

  > ## Source Workbook Layout

  > T
- `tool` (122 chars)
  > [{"col_0": null, "col_1": "Issue Year:", "col_2": 2027}, {"col_0": null, "col_1": "Mortality Improvement", "col_2": "On"}]
- `tool` (2574 chars)
  > [{"Base Mortality Rate Tables": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null}, {"Base Mortality Rate Tables": "2012IAMF.fac", "col_1": null, "col_2": null, "col_3": null, "col_4": "2012IAMF.fac", "col_5": null, "col_6": null}, {"Base Mortality Rate T
- `tool` (1264 chars)
  > [{"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "Improvement_ProjectionScaleG2.fac", "col_1": null, "col_2": null}, {"Mortality Improvement": null, "col_1": null, "col_2": null}, {"Mortality Improvement": "AttainedAge", "col_1": "Male", "col_2": "Female"}, {
- `ai` (703 chars)
  > [{"type": "text", "text": "Excellent! I now have a clear picture of all key sheets. Let me render the summary and extraction plan cards, and also read the `Qx Table` sheet to confirm its structure."}, {"type": "tool_use", "name": "read_data_from_excel", "input": {"s3_key": "e2e-analysis-test/2024 An
- `tool` (15503 chars)
  > [{"Mortality Rates by Issue Age / Projection Year": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null, "col_7": null, "col_8": null, "col_9": null, "col_10": 0.0020253894318713554, "col_11": 2.0253894318713552, "col_12": null, "col_13": null, "col_14": nu
- `tool` (15269 chars)
  > [{"Cumulative Mortality Improvement Scale by Issue Age / Projection Year": null, "col_1": null, "col_2": null, "col_3": null, "col_4": null, "col_5": null, "col_6": null, "col_7": null, "col_8": null, "col_9": null, "col_10": null, "col_11": null, "col_12": null, "col_13": null, "col_14": null, "col
- `ai` (423 chars)
  > [{"type": "text", "text": "I have a thorough understanding of the workbook. Now let me render the UI cards."}, {"type": "tool_use", "name": "renderSummaryCard", "input": {"doc_name": "2024 Annuitization Mortality with Improvement.xlsx", "page_count": 1, "table_count": 2, "rate_types": ["Annuitizatio
- `tool` (20 chars)
  > renderSummaryCard:ok
- `ai` (1213 chars)
  > [{"type": "tool_use", "name": "renderExtractionPlan", "input": {"tables": [{"table_id": "0", "rate_type": "Annuitization Mortality \u2013 Male (Improvement-Adjusted)", "column_mappings": {"col_0 (Base_Mortality_Rate)": "Age", "col_1 (Base_Mortality_Rate)": "Rate (Base)", "col_0 (Mortality_Improvemen
- `tool` (23 chars)
  > renderExtractionPlan:ok

**Response:** 8531 chars

**Response preview:**
```
All data has been read and the UI has been rendered. Here is the final extraction plan:

```json
{
  "tables": [
    {
      "table_id": 0,
      "doc_id": "excel:2024 Annuitization Mortality with Improvement.xlsx",
      "rate_type": "Annuitization Mortality",
      "format_name": "mortality-improvement",
      "sheet_name": "Base_Mortality_Rate",
      "column_assignments": {
        "0": "Age",
        "1": "Rate",
        "4": "Age",
        "5": "Rate"
      },
      "confidence": 0.88,
      "needs_clarification": false
    },
    {
      "table_id": 1,
      "doc_id": "excel:2024 Annuit
```

### HITL: `confirmExtractionPlan`

- **Time:** 08:08:01.381
- **Auto-response:** `{"action": "confirmed"}`

---

## Node: `plan_confirmation_hitl_node`

**Phase on exit:** `plan_ready`

### State Output

```json
{}
```

---

## Node: `extraction_node`

**Phase on exit:** `review_ready`

### State Output

```json
{
  "phase": "review_ready",
  "cir_document": {
    "atoms": [
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": null,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": null,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 0,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.001801,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 1,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.00045,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 2,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000287,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 3,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000199,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 4,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000152,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 5,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000139,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 6,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.00013,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 7,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000122,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 8,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000105,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 9,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 9.8e-05,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 10,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 9.4e-05,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 11,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 9.6e-05,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 12,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000105,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 13,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.00012,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 14,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000146,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 15,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000174,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 16,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000199,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 17,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.00022,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 18,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000234,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 19,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000245,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 20,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000253,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 21,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.00026,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 22,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000266,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 23,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000272,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 24,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000275,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 25,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000277,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 26,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000284,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 27,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.00029,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 28,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.0003,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 29,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000313,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 30,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000333,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 31,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000357,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 32,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000375,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 33,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.00039,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 34,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000405,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 35,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000424,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 36,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000447,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 37,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000476,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 38,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000514,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 39,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.00056,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 40,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000613,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 41,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000667,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 42,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000723,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 43,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000774,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 44,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000823,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 45,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000866,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 46,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000917,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 47,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.000983,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 48,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.001072,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 49,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.001168,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 50,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.00129,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 51,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.001453,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 52,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.001622,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 53,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.001792,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 54,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.001972,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 55,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.002166,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 56,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.002393,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 57,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.002666,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 58,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.003,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 59,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.003393,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 60,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.003844,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 61,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.004352,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 62,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.004899,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 63,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.005482,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 64,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.006118,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 65,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.006829,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 66,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.007279,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 67,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.007821,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 68,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.008475,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 69,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.009234,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 70,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.010083,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 71,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.011011,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 72,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.01203,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 73,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.013154,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 74,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.014415,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 75,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.015869,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 76,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.017555,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 77,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.0195,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 78,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.021758,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 79,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.024412,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 80,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.027579,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 81,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.031501,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 82,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.036122,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 83,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.041477,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 84,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.047589,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 85,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.054441,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 86,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.061972,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 87,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.070155,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 88,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.078963,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 89,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.088336,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 90,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.098197,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 91,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.108323,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 92,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.119188,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 93,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.131334,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 94,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.145521,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 95,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.162722,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 96,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.18212,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 97,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.199661,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 98,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.217946,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 99,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.236834,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 100,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.256357,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 101,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.283802,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 102,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.304716,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 103,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.325819,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 104,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.346936,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 105,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.367898,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 106,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.387607,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 107,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.4,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 108,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.4,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 109,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.4,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 110,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.4,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 111,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.4,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 112,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.4,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 113,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.4,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 114,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.4,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 115,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.4,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 116,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.4,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 117,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.4,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 118,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.4,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 119,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.4,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 120,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": 0.4,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": null,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": null,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 0,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 1,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 2,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 3,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 4,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 5,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 6,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 7,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 8,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 9,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 10,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 11,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 12,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 13,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 14,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 15,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 16,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 17,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 18,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 19,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 20,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 21,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 22,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 23,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 24,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 25,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 26,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 27,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 28,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 29,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 30,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 31,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 32,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 33,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 34,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 35,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 36,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 37,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 38,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 39,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 40,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 41,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 42,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 43,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 44,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 45,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 46,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 47,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 48,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 49,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 50,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 51,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 52,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 53,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 54,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 55,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 56,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 57,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 58,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 59,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 60,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 61,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 62,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 63,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 64,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 65,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 66,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 67,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 68,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 69,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 70,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 71,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 72,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 73,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 74,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 75,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 76,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 77,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 78,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 79,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 80,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 81,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 82,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 83,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 84,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 85,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 86,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 87,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 88,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 89,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 90,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 91,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 92,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 93,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 94,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 95,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 96,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 97,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 98,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 99,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 100,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 101,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 102,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 103,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 104,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 105,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 106,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 107,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 108,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 109,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 110,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 111,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 112,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 113,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 114,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 115,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 116,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 117,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 118,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 119,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      },
      {
        "schema_type": "age_duration",
        "rate_id": "",
        "rate_type": "Annuitization Mortality",
        "age": 120,
        "gender": null,
        "band": null,
        "uw_class": null,
        "rate": null,
        "duration": null,
        "rule": null,
        "effective_date": null,
        "start_date": null,
        "declared_rate": null,
        "investment_code": null,
        "rate_duration_period_code": null,
        "multiplier": null,
        "provenance_id": null,
        "validation_flags": []
      }
    ],
    "source_file": "2024 Annuitization Mortality with Improvement.xlsx",
    "extraction_timestamp": "2026-05-18 08:08:26.227851",
    "carrier_config_name": null,
    "overall_confidence_score": null
  },
  "sidecar": {},
  "validation_result": {
    "total_rows": 246,
    "flagged_count": 125,
    "flags": [
      {
        "atom_index": 0,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 1,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 123,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 124,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 125,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 126,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 127,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 128,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 129,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 130,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 131,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 132,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 133,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 134,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 135,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 136,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 137,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 138,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 139,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 140,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 141,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 142,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 143,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 144,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 145,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 146,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 147,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 148,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 149,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 150,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 151,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 152,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 153,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 154,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 155,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 156,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 157,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 158,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 159,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 160,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 161,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 162,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 163,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 164,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 165,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 166,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 167,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 168,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 169,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 170,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 171,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 172,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 173,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 174,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 175,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 176,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 177,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 178,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 179,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 180,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 181,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 182,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 183,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 184,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 185,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 186,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 187,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 188,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 189,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 190,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 191,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 192,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 193,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 194,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 195,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 196,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 197,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 198,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 199,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 200,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 201,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 202,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 203,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 204,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 205,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 206,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 207,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 208,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 209,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 210,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 211,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 212,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 213,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 214,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 215,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 216,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 217,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 218,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 219,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 220,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 221,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 222,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 223,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 224,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 225,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 226,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 227,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 228,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 229,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 230,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 231,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 232,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 233,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 234,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 235,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 236,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 237,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 238,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 239,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 240,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 241,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 242,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 243,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 244,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      },
      {
        "atom_index": 245,
        "flags": [
          {
            "reason": "rate is required for AGE_DURATION/ATTAINED_AGE schema",
            "severity": "error"
          }
        ]
      }
    ]
  }
}
```

### MCP Tool Calls

#### `read_data_from_excel` — 08:08:04.695

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx", "sheet_name": "Base_Mortality_Rate"}
```
**Output (OK):**
```
[{"type": "text", "text": "[{\"Base Mortality Rate Tables\":null,\"col_1\":null,\"col_2\":null,\"col_3\":null,\"col_4\":null,\"col_5\":null,\"col_6\":null},{\"Base Mortality Rate Tables\":\"2012IAMF.fac\",\"col_1\":null,\"col_2\":null,\"col_3\":null,\"col_4\":\"2012IAMF.fac\",\"col_5\":null,\"col_6\":null},{\"Base Mortality Rate Tables\":null,\"col_1\":null,\"col_2\":null,\"col_3\":null,\"col_4\":null,\"col_5\":null,\"col_6\":null},{\"Base Mortality Rate Tables\":\"Gender:\",\"col_1\":\"Male\",\"col_2\":null,\"col_3\":null,\"col_4\":\"Gender:\",\"col_5\":\"Female\",\"col_6\":null},{\"Base Mortality Rate Tables\":\"Age[x]\",\"col_1\":\"q x+0\",\"col_2\":\"Age x+0\",\"col_3\":null,\"col_4\":\"Age[x]\",\"col_5\":\"q x+0\",\"col_6\":\"Age x+0\"},{\"Base Mortality Rate Tables\":0,\"col_1\":0.001783,\"col_2\":0,\"col_3\":null,\"col_4\":0,\"col_5\":0.001801,\"col_6\":0},{\"Base Mortality Rate Tables\":1,\"col_1\":0.000446,\"col_2\":1,\"col_3\":null,\"col_4\":1,\"col_5\":0.00045,\"col_6\":1},{\"Base Mortality Rate Tables\":2,\"col_1\":0.000306,\"col_2\":2,\"col_3\":null,\"col_4\":2,\"col_5\":0.000287,\"col_6\":2},{\"Base Mortality Rate Tables\":3,\"col_1\":0.000254,\"col_2\":3,\"col_3\":null,\"col_4\":3,\"col_5\":0.000199,\"col_6\":3},{\"Base Mortality Rate Tables\":4,\"col_1\":0.000193,\"col_2\":4,\"col_3\":null,\"col_4\":4,\"col_5\":0.000152,\"col_6\":4},{\"Base Mortality Rate Tables\":5,\"col_1\":0.000186,\"col_2\":5,\"col_3\":null,\"col_4\":5,\"col_5\":0.000139,\"col_6\":5},{\"Base Mortality Rate Tables\":6,\"col_1\":0.000184,\"col_2\":6,\"col_3\":null,\"col_4\":6,\"col_5\":0.00013,\"col_6\":6},{\"Base Mortality Rate Tables\":7,\"col_1\":0.000177,\"col_2\":7,\"col_3\":null,\"col_4\":7,\"col_5\":0.000122,\"col_6\":7},{\"Base Mortality Rate Tables\":8,\"col_1\":0.000159,\"col_2\":8,\"col_3\":null,\"col_4\":8,\"col_5\":0.000105,\"col_6\":8},{\"Base Mortality Rate Tables\":9,\"col_1\":0.000143,\"col_2\":9,\"col_3\":null,\"col_4\":9,\"col_5\":0.000098,\"col_6\":9},{\"Base Mo
... [14161 chars truncated]
```

#### `read_data_from_excel` — 08:08:09.328

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx", "sheet_name": "Mortality_Improvement_Scale"}
```
**Output (OK):**
```
[{"type": "text", "text": "[{\"Mortality Improvement\":null,\"col_1\":null,\"col_2\":null},{\"Mortality Improvement\":\"Improvement_ProjectionScaleG2.fac\",\"col_1\":null,\"col_2\":null},{\"Mortality Improvement\":null,\"col_1\":null,\"col_2\":null},{\"Mortality Improvement\":\"AttainedAge\",\"col_1\":\"Male\",\"col_2\":\"Female\"},{\"Mortality Improvement\":0,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":1,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":2,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":3,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":4,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":5,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":6,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":7,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":8,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":9,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":10,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":11,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":12,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":13,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":14,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":15,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":16,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":17,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":18,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":19,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":20,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":21,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":22,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":23,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":24,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":25,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":26,\"col_1\":0.01,\"col_2\":0.01},{\"Mortality Improvement\":27
... [5778 chars truncated]
```

#### `read_data_from_excel` — 08:08:13.865

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx", "sheet_name": "Qx Table"}
```
**Output (OK):**
```
[{"type": "text", "text": "[{\"Mortality Rates by Issue Age / Projection Year\":null,\"col_1\":null,\"col_2\":null,\"col_3\":null,\"col_4\":null,\"col_5\":null,\"col_6\":null,\"col_7\":null,\"col_8\":null,\"col_9\":null,\"col_10\":0.0020253894318713554,\"col_11\":2.0253894318713552,\"col_12\":null,\"col_13\":null,\"col_14\":null,\"col_15\":null,\"col_16\":null,\"col_17\":null,\"col_18\":null,\"col_19\":null,\"col_20\":null,\"col_21\":null,\"col_22\":null,\"col_23\":null,\"col_24\":null,\"col_25\":null,\"col_26\":null,\"col_27\":null,\"col_28\":null,\"col_29\":null,\"col_30\":null,\"col_31\":null,\"col_32\":null,\"col_33\":null,\"col_34\":null,\"col_35\":null,\"col_36\":null,\"col_37\":null,\"col_38\":null,\"col_39\":null,\"col_40\":null,\"col_41\":null,\"col_42\":null,\"col_43\":null,\"col_44\":null,\"col_45\":null,\"col_46\":null,\"col_47\":null,\"col_48\":null,\"col_49\":null,\"col_50\":null,\"col_51\":null,\"col_52\":null,\"col_53\":null,\"col_54\":null,\"col_55\":null,\"col_56\":null,\"col_57\":null,\"col_58\":null,\"col_59\":null,\"col_60\":null,\"col_61\":null,\"col_62\":null,\"col_63\":null,\"col_64\":null,\"col_65\":null,\"col_66\":null,\"col_67\":null,\"col_68\":null,\"col_69\":null,\"col_70\":null,\"col_71\":null,\"col_72\":null,\"col_73\":null,\"col_74\":null,\"col_75\":null,\"col_76\":null,\"col_77\":null,\"col_78\":null,\"col_79\":null,\"col_80\":null,\"col_81\":null,\"col_82\":null,\"col_83\":null,\"col_84\":null,\"col_85\":null,\"col_86\":null,\"col_87\":null,\"col_88\":null,\"col_89\":null,\"col_90\":null,\"col_91\":null,\"col_92\":null,\"col_93\":null,\"col_94\":null,\"col_95\":null,\"col_96\":null,\"col_97\":null,\"col_98\":null,\"col_99\":null,\"col_100\":null,\"col_101\":null,\"col_102\":null,\"col_103\":null,\"col_104\":null,\"col_105\":null,\"col_106\":null,\"col_107\":null,\"col_108\":null,\"col_109\":null,\"col_110\":null,\"col_111\":null,\"col_112\":null,\"col_113\":null,\"col_114\":null,\"col_115\":null,\"col_116\":null,\"col_117\":null,\"c
... [290473 chars truncated]
```

#### `read_data_from_excel` — 08:08:20.294

**Input:**
```json
{"s3_key": "e2e-analysis-test/2024 Annuitization Mortality with Improvement.xlsx", "sheet_name": "Qx Table"}
```
**Output (OK):**
```
[{"type": "text", "text": "[{\"Mortality Rates by Issue Age / Projection Year\":null,\"col_1\":null,\"col_2\":null,\"col_3\":null,\"col_4\":null,\"col_5\":null,\"col_6\":null,\"col_7\":null,\"col_8\":null,\"col_9\":null,\"col_10\":0.0020253894318713554,\"col_11\":2.0253894318713552,\"col_12\":null,\"col_13\":null,\"col_14\":null,\"col_15\":null,\"col_16\":null,\"col_17\":null,\"col_18\":null,\"col_19\":null,\"col_20\":null,\"col_21\":null,\"col_22\":null,\"col_23\":null,\"col_24\":null,\"col_25\":null,\"col_26\":null,\"col_27\":null,\"col_28\":null,\"col_29\":null,\"col_30\":null,\"col_31\":null,\"col_32\":null,\"col_33\":null,\"col_34\":null,\"col_35\":null,\"col_36\":null,\"col_37\":null,\"col_38\":null,\"col_39\":null,\"col_40\":null,\"col_41\":null,\"col_42\":null,\"col_43\":null,\"col_44\":null,\"col_45\":null,\"col_46\":null,\"col_47\":null,\"col_48\":null,\"col_49\":null,\"col_50\":null,\"col_51\":null,\"col_52\":null,\"col_53\":null,\"col_54\":null,\"col_55\":null,\"col_56\":null,\"col_57\":null,\"col_58\":null,\"col_59\":null,\"col_60\":null,\"col_61\":null,\"col_62\":null,\"col_63\":null,\"col_64\":null,\"col_65\":null,\"col_66\":null,\"col_67\":null,\"col_68\":null,\"col_69\":null,\"col_70\":null,\"col_71\":null,\"col_72\":null,\"col_73\":null,\"col_74\":null,\"col_75\":null,\"col_76\":null,\"col_77\":null,\"col_78\":null,\"col_79\":null,\"col_80\":null,\"col_81\":null,\"col_82\":null,\"col_83\":null,\"col_84\":null,\"col_85\":null,\"col_86\":null,\"col_87\":null,\"col_88\":null,\"col_89\":null,\"col_90\":null,\"col_91\":null,\"col_92\":null,\"col_93\":null,\"col_94\":null,\"col_95\":null,\"col_96\":null,\"col_97\":null,\"col_98\":null,\"col_99\":null,\"col_100\":null,\"col_101\":null,\"col_102\":null,\"col_103\":null,\"col_104\":null,\"col_105\":null,\"col_106\":null,\"col_107\":null,\"col_108\":null,\"col_109\":null,\"col_110\":null,\"col_111\":null,\"col_112\":null,\"col_113\":null,\"col_114\":null,\"col_115\":null,\"col_116\":null,\"col_117\":null,\"c
... [290473 chars truncated]
```

### HITL: `approveAndExport`

- **Time:** 08:08:26.244
- **Auto-response:** `{"action": "approved"}`

---

## Node: `approval_hitl_node`

**Phase on exit:** `approved`

### State Output

```json
{
  "phase": "approved"
}
```

---

## Node: `export_node`

**Phase on exit:** `exported`

### State Output

```json
{
  "phase": "exported",
  "output_s3_key": "lai-1393/output/2024 Annuitization Mortality with Improvement_age_duration_20260518080826.csv",
  "download_url": "https://gen-ai-dev-team.s3.amazonaws.com/lai-1393/output/2024%20Annuitization%20Mortality%20with%20Improvement_age_duration_20260518080826.csv?AWSAccessKeyId=ASIAYQS74FDA6Q2Q44RH&Signature=TM%2FIb3h7gGLddWheLz2F13%2BB5Jo%3D&x-amz-security-token=IQoJb3JpZ2luX2VjEPH%2F%2F%2F%2F%2F%2F%2F%2F%2F%2FwEaCXVzLWVhc3QtMSJGMEQCID0yp5Bb22GqpPwOgErc12Y4C7UU%2Fi1nmEzPjgJXOfx3AiBcBaMYAQlymIHagXsqAy41tkfycV%2FGMh8waiLkHx5gBCqZAwi5%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F8BEAAaDDU4NTM5MDM2ODk2MSIMruqezJ7%2Bgf%2BYp7qJKu0Cqov%2FSbWa5IXH%2FKkf4k9nJg2jVIKcK49UYQii5QIhsWUM1dQS0wJiH0tuSIh8tTCDXHFR%2FQwQElN%2FN%2Fo4zFgFW22LCCsyfijIK9w1AXSXXbAAM6x%2FzYNxjGWiRg3Pfasy8x2BwZcgc3ADGmrNGQMuyhCwJL%2FU0tCK6r0%2Bf5Vf8lrIF%2Bc5rkAxonfPhZN5D5mxdjeiNsM164CDjJZy7cte6EekHH7tP8Wb%2BIeQCUFdQ6ZefYrbptfw7aed5jYaRnIFQJ0abDIghvl0jfeAJ7%2BJQktP5mVefD7SiLWCPgXQz%2FwmFe4%2BC3mv6BX0LwUUtplx9uEqj6Hxr%2F5DCCsgDV4Wfzvst71i1hjg3JfuPvEpQSO2XU1or5EV%2B1enTofh5B%2BKfUUoHy%2BQhrZ9m8pecjTBgpSKckfQkayKyFTT1ZIfo0knF%2FsQ3Uabi8PPDq80dCchnVp3rXyPz2fpYH1yhjOtNxG%2BsABMzmoC5XZs%2F64wr5Cr0AY6pQHEmurlfZGD5ld%2F%2FhP%2B7SGTzri%2BtFYBddoeMRiKzXKECFqVyx24OukprfGm7rJTTLZUuiL%2BZl36q50DJN8ZRv7eVcAV%2F376oRCHKoOpK3WiEtCpHCoct%2BIbpMk4ksQc6WpzQ6KUT6szNXUINL1NnlJxtuWxZ27d9s548MkqyXjRJ8Hjg%2FCutp8XtQvnNdcP6YbYmCMmuSDJQH7uEFyOUBgMF3X0fVE%3D&Expires=1779178108"
}
```

---

## MCP Call Summary

| Tool | Calls |
|------|-------|
| `get_workbook_metadata` | 3 |
| `list_drift_alerts` | 2 |
| `read_data_from_excel` | 13 |
| `search_past_experiences` | 2 |

---

## LLM Call Summary

**Total LLM rounds:** 12
**Total tool calls requested by LLM:** 24

---

## Result: PASS

**Output CSV:** `C:\Users\sm_gontis\OneDrive - EXLService.com (I) Pvt. Ltd\Desktop\Jira\LAI-1393\backend\test_output\rate_file_analysis.csv`
**S3 key:** `lai-1393/output/2024 Annuitization Mortality with Improvement_age_duration_20260518080826.csv`
**Size:** 9,313 bytes

**Data rows:** 246

**CSV preview (header + first 5 rows):**
```csv
rate_id,rate_type,age,gender,band,uw_class,duration,rate
,Annuitization Mortality,,,,,,
,Annuitization Mortality,,,,,,
,Annuitization Mortality,0,,,,,0.001801
,Annuitization Mortality,1,,,,,0.00045
,Annuitization Mortality,2,,,,,0.000287
```

