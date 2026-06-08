---
stepsCompleted: [1, 2, 3]
inputDocuments:
  - 'input data format/Age and Duration/Nationwide-Cash Value/HVWL_CV-Rates.xlsx'
  - 'input data format/Age and Duration/Oxford/Oxford_GLWB200, GLWB210, & GLWB320 Rates 202310.xlsx'
  - 'input data format/Attained-Issue Age/5STAR/5STAR-BGL_VGL AD_D Ratekeys Needed 10312023.xlsx'
  - 'input data format/Attained-Issue Age/5STAR/EXL_BGL_VGL Ratekeys Needed 10312023.xlsx'
  - 'input data format/Attained-Issue Age/Nationwide/legacy_comm_rate.xlsx'
  - 'input data format/Declared Interest Rates/Oxford/Oxford_FIA500, FIA510, FIA600, FIA700, & MYGA Rates 202310.xlsx'
  - 'ref projects/exl-genai-productconfig-rate-extraction/ (full Lambda project)'
  - 'ref projects/pathpro rates/ (full Pathway project)'
  - 'ref projects/New folder/NW- Premium Rate process (1).docx'
  - 'ref projects/excel-mcp-server.md'
  - 'ref projects/agent file serch .md'
session_topic: 'AI agent for insurance rate data extraction and conversion to LifePRO upload formats'
session_goals: 'Generate innovative ideas for agent architecture, parsing strategies, clarification flows, format detection, and edge case handling'
selected_approach: 'progressive-flow'
techniques_used: ['Morphological Analysis']
ideas_generated: 36
context_file: ''
---

# Brainstorming Session Results

**Facilitator:** Sm_gontis
**Date:** 2026-04-15

---

## Session Overview

**Topic:** Design an AI agent that extracts and converts variable-format insurance rate data (Excel/PDF) into three structured LifePRO upload formats: Age-Duration, Attained/Issue Age, and Declared Interest Rates.

**Goals:**
- Agent architecture and orchestration
- Parsing strategies for wide/compact/multi-sheet/PDF inputs
- Clarification question flows before processing
- Output format detection (user-specified vs inferred)
- Handling edge cases (merged cells, formulas, irregular layouts)

---

## Problem Context (Discovered During Session)

### The Core Problem
BA analysts currently act as the "agent" — they:
1. Receive client rate files (Excel mostly, rare PDF)
2. Read and interpret the file structure
3. Identify gaps / missing information
4. Email clients clarifying questions
5. Manually reformat data into LifePRO upload templates

**The agent must replace the mechanical parts of this BA workflow.**
Most BA time is spent on: (a) figuring out what columns mean and where rates are, (b) the actual copy-paste reformatting, and (c) emailing clients when something is missing.

### The Three LifePRO Output Formats

**1. Age & Duration** (`LifePRO-Age Duration Upload Template.csv`)
```
Rate ID | Rate Type | Age | Gender | Band | UW Class | Duration | Rate
```
Rate table indexed by age + policy duration year.

**2. Attained / Issue Age** (`LifePRO-Attained Age Upload Template.csv`)
```
Rate ID | Rate Type | Gender | Band | UW Class | Age | Rate
```
Rate table indexed by age only (no duration dimension).

**3. Declared Interest Rates** (`LifePRO-Declared Int Upload Template.csv`)
```
Rate ID | Rate Type | Rule | Effective Date | Start Date | Declared Rate | Investment Code | Rate Duration Period Code | Duration | Multiplier
```
Interest rate schedule with dates, rules, multipliers.

### Input File Landscape (Analyzed)

| Source | Category | Layout Pattern |
|--------|----------|---------------|
| HVWL_CV-Rates.xlsx | Age & Duration | Wide: multi-row headers, duration ranges as columns (1-10, 11-20...), CLASS-BASE-SUB section markers |
| Oxford GLWB*.xlsx | Age & Duration | Wide: age as columns, effective dates as rows, merged cells, 7 product sheets |
| 5STAR ratekeys (22 sheets) | Attained Age | Compact pairs: age+rate side-by-side horizontally, multiple per row |
| EXL ratekeys (107 sheets) | Attained Age | Same compact pair layout, master/index sheets for navigation |
| Nationwide legacy_comm_rate.xlsx | Attained Age | Mainframe-style fixed columns, duration as columns, 17 sheets |
| Oxford FIA/MYGA (15 sheets) | Declared Rates | Wide: years as columns, effective dates as rows, some VLOOKUP formulas |
| Pathway BD Deal Codes | Age-Duration + Issue Age | Commission rates by agent code, FYP/TY2P pairs, options A/B/C/D |
| Nationwide DB2 C_GROSS_PRM | Issue Age | 128,121 rows, 8-digit composite plan code, discount-based UW class calc |

### Reference Projects Analyzed

**1. exl-genai-productconfig-rate-extraction (AWS Lambda)**
- Architecture: Lambda + S3 + modular processor routing
- Format detection: `data_type_identifier.py` — column-name pattern matching, recognizes 6 formats
- Processors: HVWL_CV, GLWB210, GLWB320, CFO (4 variants), AttainedAge, MortalityImprovement
- Critical gap: No LLM anywhere. Every new client requires developer to write custom processor.
- Critical gap: Gender/Band/UW Class hardcoded per processor.
- Critical gap: No clarification flow — fails silently on unknown formats.

**2. pathpro rates (3-script pipeline)**
- Scripts: extract → convert → consolidate (3 separate steps)
- Hardcoded: row offsets, sheet names, age bands, Duration 1 = 0, Gender=M, Band=1, UW Class=X
- Output: Age_Duration_Consolidated.csv (136,224 rows) + Issue_Age_Consolidated.csv (5,160 rows)
- Critical gap: Not reusable — every constant is baked into the script.

**3. Nationwide DB2 (CFO processor + process doc)**
- Process documented in a `.docx` file describing the 8-digit composite plan code formula
- Plan Code = Mortality(2) + Interest(1) + EBS(1) + BasicPlan(3) + Gender(1)
- UW Class discount formulas: S=base, N=base-NS_DISC, P=base-PFD_DISC, T=base
- Critical insight: The process doc IS the transformation spec — currently human-readable only.

**Universal pattern across all 3 projects:** Every new client = developer writes new code. This is the fundamental problem the agent must solve.

---

## Technique Selection

**Approach:** Progressive Technique Flow
**Journey Design:** Systematic development from exploration to action

**Techniques:**
- **Phase 1 - Exploration:** Morphological Analysis — map every agent dimension
- **Phase 2 - Pattern Recognition:** Six Thinking Hats — evaluate from 6 perspectives
- **Phase 3 - Development:** Assumption Reversal — harden the best concepts
- **Phase 4 - Action Planning:** Decision Tree Mapping — produce deployable spec

---

## Phase 1: Morphological Analysis — Ideas Generated

### Dimension 1: Input Methods

**[Input #1]: Drop-Zone Upload**
_Concept:_ User drags files into a UI; agent auto-detects file types and queues them.
_Novelty:_ Agent treats every upload as a "mystery box" — classification happens before human interaction.

**[Input #2]: Email Attachment Listener**
_Concept:_ Agent monitors an inbox; when rate files arrive as attachments, it auto-ingests.
_Novelty:_ Zero-friction — no new UI. Works with existing email workflow.

**[Input #3]: Folder Watcher / Hot Folder**
_Concept:_ Agent watches a network folder; any new file dropped is auto-processed.
_Novelty:_ Works with existing file-sharing workflows — no UI at all.

**[Input #4]: API Endpoint**
_Concept:_ Downstream systems POST files directly to the agent via REST.
_Novelty:_ Enables embedding in larger insurance data pipelines.

**[Input #5]: Chat-Based File Share**
_Concept:_ User uploads files directly into a conversation window; clarification Q&A and processing happen in one thread.
_Novelty:_ All-in-one UX — no context switching.

**[Input #6]: Email Thread Interceptor**
_Concept:_ Agent sits in the BA's email workflow — client sends file → agent intercepts, parses, flags gaps, drafts reply.
_Novelty:_ Zero workflow change for client OR analyst. Agent shadows the human.

**[Input #7]: BA Analyst Hand-Off Assistant**
_Concept:_ BA forwards file to agent with a one-line note ("Oxford, Age-Duration, Rate ID = GLWB210").
_Novelty:_ Analyst stays in control; agent handles mechanical transformation.

**[Input #8]: Client Portal Upload**
_Concept:_ Clients upload directly to portal; agent processes and flags gaps before BA sees the file.
_Novelty:_ Catches problems earlier — quality shifted left.

**[Input #9]: Analyst Workbench Plugin**
_Concept:_ Agent lives as a sidebar inside Excel/Outlook — analyst opens file, clicks "Process."
_Novelty:_ No context switch; agent feels like a power tool.

---

### Dimension 2: Gap-Finding / Clarification

**[Gap #1]: Pre-Flight Checklist**
_Concept:_ Before doing anything, agent runs a structured checklist — does it have Age? Duration? Gender? Rate values? Reports exactly what's missing vs. present.
_Novelty:_ Turns BA's intuitive gap-spotting into an auditable, repeatable process.

**[Gap #2]: Confidence-Scored Extraction**
_Concept:_ Agent extracts everything it can, assigns a confidence score to each field (e.g., "Age: 95% | Gender: assumed Male 60% | Rate ID: unknown").
_Novelty:_ BA only intervenes on low-confidence fields — not every field.

**[Gap #3]: Client-Specific Memory**
_Concept:_ Agent remembers how each client formatted data in past files. First file = full Q&A. Tenth file = near-automatic.
_Novelty:_ System gets smarter with every client file processed.

**[Gap #4]: Draft Client Email Generator**
_Concept:_ When gaps found, agent drafts a ready-to-send email to the client listing exactly what's needed.
_Novelty:_ BA just reviews and clicks send. Saves 15-30 min of email writing per file.

**[Gap #5]: Show-Don't-Tell Sample Request**
_Concept:_ Instead of asking "what is your Rate ID format?", agent shows a sample output row and asks "what value goes in this column?"
_Novelty:_ Non-technical clients understand visual examples far better than field definitions.

---

### Dimension 3: Architecture Patterns (from ref project analysis)

**[Arch #1]: LLM as Format Detective, Code as Executor**
_Concept:_ LLM handles only the "unknown" — when data_type_identifier returns 'invalid', LLM inspects and maps. Existing hardcoded processors still run for known formats.
_Novelty:_ Keep battle-tested processors for Oxford/CFO/HVWL; LLM only activates for net-new clients.

**[Arch #2]: Transformation Config File per Client**
_Concept:_ Agent generates a YAML/JSON mapping config per client — which columns map where, what constants to fill, what the Rate ID formula is. Human-readable and BA-editable.
_Novelty:_ New client = new config file, not new processor code.

**[Arch #3]: The Clarification Interview as Structured JSON**
_Concept:_ Before extraction, agent produces a structured "interview document" — questions with file's best-guess answers pre-filled. BA reviews, corrects, approves. Then extraction runs.
_Novelty:_ Q&A is auditable and repeatable — same file processed twice asks same questions.

**[Arch #4]: Two-Pass Extraction — Try Then Verify**
_Concept:_ Pass 1: extract everything with confidence scores. Pass 2: show BA 5-10 output rows side-by-side with source data — "does this look right?"
_Novelty:_ Visual spot-check replaces abstract "did I map this correctly?"

**[Arch #5]: Client Profile Memory**
_Concept:_ First time client sends a file, agent asks full questions and saves an "Oxford profile." Second time, agent auto-applies the profile and only asks about new gaps.
_Novelty:_ BA effort drops toward zero for repeat clients.

**[Arch #6]: Extend Existing Lambda, Don't Replace It**
_Concept:_ Keep existing Lambda/S3 architecture as-is. Add orchestrator agent layer on top for clarification, payload building, and post-processing validation.
_Novelty:_ Zero risk to production pipeline. Agent layer is purely additive.

**[Arch #7]: Self-Growing Format Library**
_Concept:_ When LLM successfully processes a new unseen format, it generates a detection signature and adds it to data_type_identifier automatically.
_Novelty:_ Format library grows with every new client — no developer needed after first successful extraction.

---

### Dimension 4: MCP Tool Architecture

**CONFIRMED ARCHITECTURE DECISION:**
The agent will use MCP tools as its "hands" to read and write files.

**[MCP #1]: Excel MCP Server (haris-musa/excel-mcp-server)**
_Concept:_ Agent uses `get_workbook_metadata` + `read_data_from_excel(preview_only=True)` as first move on every file. Reads structure before committing to a plan.
_Key tools:_ `read_data_from_excel`, `get_workbook_metadata`, `get_merged_cells`, `write_data_to_excel`
_Novelty:_ Agent has the same "eyes" as a BA opening a file — sees sheet names, ranges, merged cells.

**[MCP #2]: PDF/Doc MCP (modified from agentic-file-search)**
_Concept:_ Fork the agentic-file-search project, replace Gemini with Claude, expose its tools as an MCP server instead of CLI. Uses Docling for PDF table extraction.
_Why this base:_ Already has 3-phase strategy (scan→preview→deep parse), Docling integration (reads PDF tables natively), and `AskHumanAction` built into workflow.
_Key tools to expose:_ `scan_folder`, `preview_file`, `parse_file`, `read`, `grep`, `glob`
_Modification needed:_ Wrap as MCP server, swap LLM from Gemini to Claude API.

**[MCP #3]: Output via Excel MCP**
_Concept:_ Agent uses `write_data_to_excel` to produce polished output workbook directly, not raw CSV text.
_Novelty:_ Output is a formatted Excel file BAs can review before uploading to LifePRO.

---

### Dimension 5: Agent Skills Content

**[Skill #1]: LifePRO Format Bible**
_Concept:_ One skill containing ALL three output schemas — exact field definitions, data types, valid values, examples, and constraints.
_Content:_ Age-Duration schema, Attained Age schema, Declared Interest schema with field-level rules.
_Why:_ Single source of truth. Update one skill when LifePRO adds a new format.

**[Skill #2]: Input Pattern Library**
_Concept:_ Skill containing natural-language descriptions of known input layouts:
- "Wide format: ages as columns, dates as rows (Oxford FIA/GLWB style)"
- "Compact pairs: age-rate horizontally in same row (5STAR/EXL ratekey style)"
- "Section-based: CLASS-BASE-SUB markers, duration ranges as columns (HVWL style)"
- "Multi-sheet lookup: master sheet + individual rate key sheets (EXL 107-sheet style)"
_Why:_ Agent recognizes familiar structures even from new clients.

**[Skill #3]: Field Derivation Rules**
_Concept:_ Skill teaching how fields are commonly derived:
- Rate ID: constant / filename / column combination / composite formula (e.g., Nationwide 8-digit)
- Gender: column value / plan code digit / hardcoded constant
- UW Class: direct column / discount calculation (S/N/P/T) / constant
- Effective Date: column / sheet name suffix / filename date
_Why:_ Agent knows exactly what questions to ask because it knows all derivation methods.

**[Skill #4]: BA Clarification Script**
_Concept:_ Scripted question flow the agent always follows:
1. "Which sheets contain rate data?"
2. "Which output format? Age-Duration / Attained Age / Declared Interest?"
3. "How to derive Rate ID?" [shows options based on file inspection]
4. "What are constant values? Gender=?, Band=?, UW Class=?"
5. "Here are 5 sample rows — does this look right?"
_Why:_ Prevents the agent from missing critical questions. Every extraction has the same quality checklist.

**[Skill #5]: Validation Rules**
_Concept:_ Self-check rules for after extraction:
- Rate values: 0-1.0 (decimal) or 0-100 (percentage)
- Age: 0-110
- Duration: 1+, consecutive
- No duplicate rows (same Rate ID + Age + Duration + Gender)
- Effective Date: valid YYYYMMDD
_Why:_ Agent catches its own mistakes before presenting output to BA.

**[Skill #6]: Client Memory**
_Concept:_ Per-client learned patterns stored as skill content:
- "Oxford: sheets named by product code, rates as columns by age, effective dates as rows"
- "5STAR: compact age-rate pairs, ratekey name in sheet tab"
- "Nationwide: 8-digit composite plan code, discount-based UW class"
- "Pathway: FYP/TY2P pairs, options A/B/C/D per agent code"
_Why:_ Repeat client files process with near-zero questions.

---

### Key Patterns from Ref Projects

**[Pattern #1]: Process Doc as Agent Input**
_Concept:_ The Nationwide `.docx` process doc describes the transformation logic in plain English. Agent could READ process docs as configuration — no developer needed to translate.
_Novelty:_ BAs already write these. The agent treats them as executable specs.

**[Pattern #2]: Composite Key Builder as Config**
_Concept:_ Nationwide's 8-position plan code reconstruction is a pattern in many insurance systems. Make it a declarable config: `"plan_code": ["col_A[1:2]", "col_B[0]", "gender_map[col_D]"]`.
_Novelty:_ Any composite key describable without code.

**[Pattern #3]: Discount Formula as Named Rule**
_Concept:_ UW Class discount logic stored as named formula config: `{"S": "GP_BASIC_PREM", "N": "GP_BASIC_PREM - GP_NS_DISC"}`.
_Novelty:_ New UW class variants need only a config update, not a code deploy.

**[Pattern #4]: Collapse 3-Script Pipeline to 1 Agent Flow**
_Concept:_ Pathway needed 3 scripts (extract → convert → consolidate). Agent collapses this to one conversation — upload file, answer questions, get both CSVs.
_Novelty:_ What took 3 scripts + developer now takes one agent session with a BA.

**[Pattern #5]: Duration Rule Registry**
_Concept:_ Named duration rules — "first_duration_zero", "forward_fill", "last_duration_repeat" — BA picks one per product.
_Novelty:_ Institutional knowledge encoded as named patterns instead of buried code.

**[Pattern #6]: Select & Ultimate Awareness**
_Concept:_ Agent recognizes Select/Ultimate rate pattern (two rate tables or duration indicator column) and explicitly asks "Does this file use Select & Ultimate rates?"
_Novelty:_ Currently breaks silently. Aware agent surfaces it explicitly.

---

## Confirmed Architecture Decision (End of Phase 1)

```
┌──────────────────────────────────────────────────┐
│  LAYER 1: CLAUDE AGENT                           │
│  ├── Skills (Skill Creator):                     │
│  │   ├── Skill #1: LifePRO Format Bible          │
│  │   ├── Skill #2: Input Pattern Library         │
│  │   ├── Skill #3: Field Derivation Rules        │
│  │   ├── Skill #4: BA Clarification Script       │
│  │   ├── Skill #5: Validation Rules              │
│  │   └── Skill #6: Client Memory                 │
│  ├── Conversation: asks Qs, remembers answers    │
│  └── Inference: reads structure, maps columns    │
├──────────────────────────────────────────────────┤
│  LAYER 2: MCP TOOLS                              │
│  ├── Excel MCP Server (haris-musa)               │
│  │   read_data, get_metadata, write_data, etc.   │
│  └── PDF/Doc MCP (fork of agentic-file-search)  │
│      scan_folder, preview_file, parse_file       │
│      Docling for PDF table extraction            │
│      Modified: Claude API instead of Gemini      │
├──────────────────────────────────────────────────┤
│  LAYER 3: FILES                                  │
│  ├── Input: .xlsx, .xls, .pdf (client files)     │
│  └── Output: LifePRO CSVs (3 formats)            │
└──────────────────────────────────────────────────┘
```

**Core design principle:** Agent = the BA brain. MCP tools = the BA's hands. Skills = the BA's institutional knowledge.

---

## Phase 2-4: PENDING

- **Phase 2 (Six Thinking Hats):** Evaluate architecture from 6 perspectives
- **Phase 3 (Assumption Reversal):** Harden concepts by flipping assumptions
- **Phase 4 (Decision Tree Mapping):** Produce deployable agent specification

---

## Session Statistics

- **Ideas generated:** 36
- **Dimensions explored:** 5 (Input, Gap-Finding, Architecture, MCP Tools, Skills)
- **Reference projects analyzed:** 3 (Lambda extractor, Pathpro, Nationwide)
- **Input file formats analyzed:** 8 source formats across 3 output categories
- **Phase 1 status:** Complete — ready for Phase 2
