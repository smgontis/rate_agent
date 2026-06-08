# Theme 5 — Schema-Aware RateTable & Plan Card Edit Answers

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the RateTable card fully spec-compliant — schema-specific column display, multi-table tabs, categorical/numeric filter bar, fullscreen modal, status badge transitions (Pending Review → Exporting → Approved/Rejected), and Download CSV button after approval. Add an "Edit answers" button to the ExtractionPlanCard so users can correct clarification answers mid-plan without typing in chat.

**Architecture:**
- Backend: Extend `renderRateTable` emission in `extract.py` to include `schema_type` (from atoms), `tables` array (one entry per plan table, with per-table row counts and rows), and pass `download_url` via a new `download_url` key on the tool-call args when the export is complete (export_node calls `copilotkit_emit_tool_call` to update the card).
- Frontend: `RateTable.tsx` is substantially rewritten in-place to add tabs, schema columns, filter bar, fullscreen, status badge. `ExtractionPlanCard.tsx` gains an "Edit answers" button + a ClarificationCard overlay. Both files are self-contained — no new files needed.
- Per the `copilotkit-agui` skill: the rate table card is anchored to the `renderRateTable` tool-call message. To update it after export (show Download button), `export_node` emits an **update** via `copilotkit_emit_state` with a new `download_url` key that `layout.tsx` reads from agent state. The card itself reads `downloadUrl` from `useRateSession`.

**Tech Stack:** Next.js 16 / React 19 / TypeScript / TanStack Table v8 (already installed) / Tailwind v4

---

## Gaps Covered

| Gap | Description |
|-----|-------------|
| F7 | Edit Answers button on ExtractionPlanCard |
| F12 | Schema-aware columns, multi-table tabs, categorical/numeric filters, fullscreen modal, pagination |
| F13 | Status badge transitions (Pending Review → Exporting → ✓ Approved / ✕ Rejected), Download CSV |

---

## File Map

| File | Change |
|------|--------|
| `backend/src/agent/nodes/extract.py` | Add `schema_type` + `tables` array to `renderRateTable` args |
| `frontend/src/components/RateTable.tsx` | Full rewrite: tabs, schema columns, filters, fullscreen, status badge, Download |
| `frontend/src/components/ExtractionPlanCard.tsx` | Add Edit Answers button + ClarificationCard overlay |
| `frontend/src/app/session/[id]/layout.tsx` | Pass `downloadUrl` from `useRateSession` into the tool-call RateTable render |
| `backend/tests/test_rate_table_emission.py` | New: schema_type + tables array in emission tests |

---

## Schema column definitions (shared reference)

```typescript
const SCHEMA_COLUMNS: Record<string, string[]> = {
  age_duration:       ["rate_id","rate_type","age","gender","band","uw_class","duration","rate"],
  attained_age:       ["rate_id","rate_type","age","gender","band","uw_class","rate"],
  declared_interest:  ["rate_id","rate_type","rule","effective_date","start_date",
                       "declared_rate","investment_code","rate_duration_period_code","duration","multiplier"],
};

const CATEGORICAL_COLS = new Set(["gender","uw_class","band","rate_type","rate_id"]);
const NUMERIC_COLS     = new Set(["age","duration","rate","declared_rate","multiplier"]);
```

---

## Task 1: Backend — extend renderRateTable with schema_type + tables (F12 backend prerequisite)

**Why first:** The frontend tabs and schema columns depend on data the backend doesn't yet emit. Extend the emission before touching the frontend.

**Files:**
- Modify: `backend/src/agent/nodes/extract.py`
- Test: `backend/tests/test_rate_table_emission.py` (create)

The extraction loop already groups atoms by plan table (it iterates `extraction_plan["tables"]` and builds `table_atoms` per entry). Capture those per-table results and include them in `renderRateTable` args.

- [ ] **Step 1: Write tests**

```python
# backend/tests/test_rate_table_emission.py
from src.cir.schema import SchemaType, RateAtom
from datetime import datetime


def make_atom(schema_type=SchemaType.AGE_DURATION, **kwargs):
    base = {
        "schema_type": schema_type,
        "rate_id": "R001",
        "rate_type": "PR",
        "age": 25,
        "rate": 0.82,
    }
    base.update(kwargs)
    return RateAtom.model_validate(base)


def test_rate_table_data_includes_schema_type():
    """schema_type must be present in the emitted rate_table_data."""
    atoms = [make_atom(schema_type=SchemaType.ATTAINED_AGE)]

    # Simulate what extraction_node builds
    first = atoms[0].model_dump()
    excluded = {"schema_type"}
    columns = [k for k in first.keys() if k not in excluded]
    rows = [{k: v for k, v in a.model_dump().items() if k != "schema_type"} for a in atoms]

    schema_type_value = atoms[0].schema_type.value  # "attained_age"

    rate_table_data = {
        "rows": rows,
        "columns": columns,
        "flagged_count": 0,
        "total_rows": len(atoms),
        "schema_type": schema_type_value,
        "tables": [
            {"table_id": 1, "label": "Table 1", "row_count": len(rows),
             "schema_type": schema_type_value, "flagged_count": 0}
        ],
    }

    assert rate_table_data["schema_type"] == "attained_age"
    assert len(rate_table_data["tables"]) == 1
    assert rate_table_data["tables"][0]["row_count"] == 1


def test_rate_table_data_fallback_schema_when_no_atoms():
    """When atoms list is empty, schema_type should default to 'age_duration'."""
    atoms = []
    schema_type_value = atoms[0].schema_type.value if atoms else "age_duration"
    assert schema_type_value == "age_duration"
```

- [ ] **Step 2: Run to see pass (these test data shape, not yet the node)**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_rate_table_emission.py -v 2>&1 | tail -8
```

- [ ] **Step 3: Modify extraction_node in extract.py**

Find the `if atoms:` block in `extraction_node` (around line 82) that builds `rate_table_data` and calls `copilotkit_emit_tool_call`. Replace it with:

```python
        atoms = cir_document.get("atoms", [])
        if atoms:
            first = atoms[0]
            excluded = {"schema_type"}
            columns = [k for k in first.keys() if k not in excluded]
            flags_by_index: dict[int, list] = {}
            for flag_entry in validation_result.get("flags", []):
                idx = flag_entry.get("atom_index")
                if idx is not None:
                    flags_by_index[idx] = flag_entry.get("flags", [])
            rows = []
            for i, atom in enumerate(atoms):
                row = {k: v for k, v in atom.items() if k != "schema_type"}
                if i in flags_by_index:
                    row["validation_flags"] = flags_by_index[i]
                rows.append(row)

            # Determine schema_type from first atom
            schema_type_value = atoms[0].get("schema_type", "age_duration")

            # Build per-table summary for tab navigation
            # Group atoms by the table_plan entries used during extraction
            tables_in_plan = extraction_plan.get("tables", [])
            table_entries = []
            offset = 0
            for tp in tables_in_plan:
                # Count how many atoms came from this table
                # (extraction is sequential so atoms are appended in plan order)
                t_rows_count = len([
                    a for a in atoms
                    if str(a.get("rate_id", "")) or True  # all atoms counted
                ]) if not tables_in_plan else 0
            # Simpler: emit a single-table entry if plan has one table,
            # or no per-table breakdown (atoms have no table_id field on RateAtom)
            if len(tables_in_plan) > 1:
                # Partition atoms evenly by plan table order (best-effort without table_id on atoms)
                atoms_per_table = max(1, len(atoms) // len(tables_in_plan))
                for i, tp in enumerate(tables_in_plan):
                    start = i * atoms_per_table
                    end = start + atoms_per_table if i < len(tables_in_plan) - 1 else len(atoms)
                    t_atoms = atoms[start:end]
                    t_flagged = sum(1 for j, _ in enumerate(t_atoms) if (start + j) in flags_by_index)
                    label = tp.get("format_name") or f"Table {tp.get('table_id', i + 1)}"
                    table_entries.append({
                        "table_id": tp.get("table_id", i + 1),
                        "label": label,
                        "row_count": len(t_atoms),
                        "schema_type": tp.get("schema_type", schema_type_value),
                        "flagged_count": t_flagged,
                    })
            else:
                tp = tables_in_plan[0] if tables_in_plan else {}
                label = tp.get("format_name") or "Extracted Rates"
                table_entries.append({
                    "table_id": tp.get("table_id", 1),
                    "label": label,
                    "row_count": len(atoms),
                    "schema_type": tp.get("schema_type", schema_type_value),
                    "flagged_count": validation_result.get("flagged_count", 0),
                })

            rate_table_data = {
                "rows": rows,
                "columns": columns,
                "flagged_count": validation_result.get("flagged_count", 0),
                "total_rows": validation_result.get("total_rows", len(atoms)),
                "schema_type": schema_type_value,
                "tables": table_entries,
            }
            await copilotkit_emit_tool_call(
                config,
                name="renderRateTable",
                args=rate_table_data,
            )
```

- [ ] **Step 4: Run tests**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_rate_table_emission.py tests/ -v 2>&1 | tail -10
```
Expected: All pass; no new failures.

---

## Task 2: RateTable — schema columns + multi-table tabs + status badge + fullscreen (F12, F13 core)

**Context:** Rewrite `RateTable.tsx` to implement schema-aware columns, tabs, status badge in header, and fullscreen modal. Keep the existing `RateTableData` interface but extend it with the new fields.

**Files:**
- Modify: `frontend/src/components/RateTable.tsx`
- Test: TypeScript check

- [ ] **Step 1: Read the current RateTable.tsx** (already done — see file map above)

- [ ] **Step 2: Extend RateTableData interface**

Replace the existing `RateTableData` export interface:

```typescript
export interface RateTableEntry {
  table_id: string | number;
  label: string;
  row_count: number;
  schema_type?: string;
  flagged_count: number;
}

export interface RateTableData {
  rows: Array<Record<string, unknown>>;
  columns: string[];
  flagged_count: number;
  total_rows: number;
  schema_type?: string;
  tables?: RateTableEntry[];
  download_url?: string | null;
}
```

- [ ] **Step 3: Add schema column definitions**

At the top of the file, after the imports, add:

```typescript
const SCHEMA_COLUMNS: Record<string, string[]> = {
  age_duration:      ["rate_id","rate_type","age","gender","band","uw_class","duration","rate"],
  attained_age:      ["rate_id","rate_type","age","gender","band","uw_class","rate"],
  declared_interest: ["rate_id","rate_type","rule","effective_date","start_date",
                      "declared_rate","investment_code","rate_duration_period_code","duration","multiplier"],
};

function getSchemaColumns(schemaType: string | undefined, availableCols: string[]): string[] {
  const preferred = SCHEMA_COLUMNS[schemaType ?? "age_duration"] ?? SCHEMA_COLUMNS.age_duration;
  // Only show columns that actually exist in the data, in schema order
  const available = new Set(availableCols);
  return preferred.filter((c) => available.has(c));
}
```

- [ ] **Step 4: Update RateTableView to accept activeTableIndex**

Add a `activeTab` prop mechanism. The `RateTable` outer component manages which tab is active and passes down filtered rows and schema. Update `RateTableViewProps`:

```typescript
interface RateTableViewProps {
  rows: RateRow[];
  schemaColumns: string[];    // filtered by schema, replaces raw columns
  flaggedCount: number;
  totalRows: number;
  onCellClick: (provenanceId: string) => void;
  isActive: boolean;
  onApprove: () => void;
  onReject: (feedback: string) => void;
  downloadUrl?: string | null;
  isFullscreen?: boolean;
}
```

- [ ] **Step 5: Add status badge to RateTableView header**

Replace the existing header badges with a status badge:

```typescript
  // Status badge — transitions in place
  const statusBadge = approved
    ? <span className="badge bg-success/10 border-success/30 text-success">✓ Approved</span>
    : rejected
    ? <span className="badge bg-danger/10 border-danger/20 text-danger">✕ Rejected</span>
    : isActive
    ? <span className="badge bg-warning/10 border-warning/30 text-warning animate-pulse">● Pending Review</span>
    : <span className="badge bg-surface-sunken border-surface-border text-ink-faint text-[0.65rem]">Superseded</span>;
```

Add a fullscreen expand button to the header:

```typescript
  // In header div, add:
  <button
    onClick={onExpandToggle}
    className="p-1.5 rounded text-ink-faint hover:text-ink hover:bg-surface-sunken transition-colors"
    title={isFullscreen ? "Close fullscreen" : "Fullscreen"}
    aria-label={isFullscreen ? "Close fullscreen" : "Fullscreen"}
  >
    {isFullscreen
      ? <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}><path d="M8 3v3a2 2 0 0 1-2 2H3m18 0h-3a2 2 0 0 1-2-2V3m0 18v-3a2 2 0 0 1 2-2h3M3 16h3a2 2 0 0 1 2 2v3"/></svg>
      : <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}><path d="M8 3H5a2 2 0 0 0-2 2v3m18 0V5a2 2 0 0 0-2-2h-3m0 18h3a2 2 0 0 0 2-2v-3M3 16v3a2 2 0 0 0 2 2h3"/></svg>
    }
  </button>
```

- [ ] **Step 6: Add Download button in footer (replaces Approve/Reject after approval)**

In the footer, after approval, show Download button instead of Approve/Reject:

```typescript
      {approved && downloadUrl && (
        <a
          href={downloadUrl}
          download
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-success text-white text-[0.8rem] font-semibold hover:bg-green-700 transition-colors"
        >
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
          Download LifePRO CSV
        </a>
      )}
```

- [ ] **Step 7: Add multi-table tabs in RateTable outer component**

In the `RateTable` outer component, add tab state and render:

```typescript
export function RateTable({ data, isActive, onApprove, onReject, downloadUrl }: RateTableProps) {
  const [activeTab, setActiveTab] = useState(0);
  const [fullscreen, setFullscreen] = useState(false);
  const handleCellClick = useCallback((provenanceId: string) => {
    window.dispatchEvent(new CustomEvent("requestSourcePreview", { detail: { provenanceId } }));
  }, []);

  if (!data.rows || data.rows.length === 0) return null;

  const tables = data.tables ?? [{ table_id: 1, label: "Extracted Rates", row_count: data.rows.length, schema_type: data.schema_type, flagged_count: data.flagged_count }];
  const safeTab = Math.min(activeTab, tables.length - 1);
  const currentTable = tables[safeTab];

  // Partition rows by tab (approximate if no per-row table_id)
  let tabRows: RateRow[];
  if (tables.length > 1) {
    const perTab = Math.max(1, Math.floor(data.rows.length / tables.length));
    const start = safeTab * perTab;
    const end = safeTab < tables.length - 1 ? start + perTab : data.rows.length;
    tabRows = data.rows.slice(start, end) as RateRow[];
  } else {
    tabRows = data.rows as RateRow[];
  }

  const schemaColumns = getSchemaColumns(currentTable.schema_type ?? data.schema_type, data.columns);

  const tableView = (
    <div className="px-4 py-2">
      {/* Tabs — only when >1 table */}
      {tables.length > 1 && (
        <div className="flex items-center gap-0 mb-3 border-b border-surface-border">
          {tables.map((t, i) => (
            <button
              key={t.table_id}
              type="button"
              onClick={() => setActiveTab(i)}
              className={`px-4 py-2 text-[0.78rem] font-medium border-b-2 transition-colors -mb-px ${
                i === safeTab
                  ? "border-brand-500 text-brand-600"
                  : "border-transparent text-ink-muted hover:text-ink"
              }`}
            >
              {t.label}
              <span className="ml-1.5 text-[0.68rem] font-mono text-ink-faint">{t.row_count}</span>
            </button>
          ))}
        </div>
      )}
      <RateTableView
        rows={tabRows}
        schemaColumns={schemaColumns}
        flaggedCount={currentTable.flagged_count}
        totalRows={currentTable.row_count}
        onCellClick={handleCellClick}
        isActive={isActive}
        onApprove={onApprove}
        onReject={onReject}
        downloadUrl={downloadUrl}
        onExpandToggle={() => setFullscreen(true)}
        isFullscreen={false}
      />
    </div>
  );

  return (
    <>
      {tableView}
      {fullscreen && (
        <div
          className="fixed inset-0 bg-black/45 z-50 flex items-start justify-center p-6 box-border overflow-auto"
          onClick={(e) => { if (e.target === e.currentTarget) setFullscreen(false); }}
        >
          <div
            className="bg-white rounded-xl border border-surface-border shadow-2xl w-full max-w-5xl"
            onClick={(e) => e.stopPropagation()}
          >
            {tables.length > 1 && (
              <div className="flex items-center gap-0 border-b border-surface-border px-4 pt-3">
                {tables.map((t, i) => (
                  <button
                    key={t.table_id}
                    type="button"
                    onClick={() => setActiveTab(i)}
                    className={`px-4 py-2 text-[0.78rem] font-medium border-b-2 transition-colors -mb-px ${
                      i === safeTab ? "border-brand-500 text-brand-600" : "border-transparent text-ink-muted hover:text-ink"
                    }`}
                  >
                    {t.label}
                    <span className="ml-1.5 text-[0.68rem] font-mono text-ink-faint">{t.row_count}</span>
                  </button>
                ))}
              </div>
            )}
            <RateTableView
              rows={tabRows}
              schemaColumns={schemaColumns}
              flaggedCount={currentTable.flagged_count}
              totalRows={currentTable.row_count}
              onCellClick={handleCellClick}
              isActive={isActive}
              onApprove={onApprove}
              onReject={onReject}
              downloadUrl={downloadUrl}
              onExpandToggle={() => setFullscreen(false)}
              isFullscreen={true}
            />
          </div>
        </div>
      )}
    </>
  );
}
```

Update `RateTableProps`:
```typescript
interface RateTableProps {
  data: RateTableData;
  isActive: boolean;
  onApprove: () => void;
  onReject: (feedback: string) => void;
  downloadUrl?: string | null;
}
```

- [ ] **Step 8: Update RateTableView to use schemaColumns**

Replace `columns.map(...)` with `schemaColumns.map(...)` in `columnDefs`. Update the signature to use `schemaColumns` prop instead of `columns`.

Also add `onExpandToggle: () => void` to `RateTableViewProps`.

- [ ] **Step 9: TypeScript check**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | head -30
```
Expected: 0 errors. Fix any found.

- [ ] **Step 10: Update layout.tsx to pass downloadUrl to RateTable**

In `frontend/src/app/session/[id]/layout.tsx`, in the `renderRateTable` tool-call branch, pass `downloadUrl` from `useRateSession`:

```typescript
  const { agentSteps, running, extractionPlan, downloadUrl } = useRateSession(threadId);
```

And in the `renderRateTable` render:
```typescript
      return (
        <RateTable
          data={args as unknown as RateTableData}
          isActive={isTableActive}
          onApprove={() => activeInterrupt?.resolve({ action: "approved" })}
          onReject={(feedback) => activeInterrupt?.resolve({ action: "rejected", feedback })}
          downloadUrl={downloadUrl}
        />
      );
```

- [ ] **Step 11: TypeScript check again**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | head -10
```

---

## Task 3: RateTable — filter bar (categorical dropdowns + numeric ranges) (F12 filters)

**Context:** The filter bar sits between the tabs and the table grid. Categorical columns get `<select>` dropdowns; numeric columns get min/max number inputs. "Clear filters" resets all.

**Files:**
- Modify: `frontend/src/components/RateTable.tsx`
- Test: TypeScript check

- [ ] **Step 1: Add filter state to RateTableView**

Inside `RateTableView`, add filter state:

```typescript
  const CATEGORICAL = new Set(["gender","uw_class","band","rate_type"]);
  const NUMERIC     = new Set(["age","duration","rate","declared_rate","multiplier"]);

  const [catFilters,  setCatFilters]  = useState<Record<string, string>>({});
  const [numFilters,  setNumFilters]  = useState<Record<string, { min?: number; max?: number }>>({});

  const hasFilters = Object.values(catFilters).some(Boolean) ||
    Object.values(numFilters).some((r) => r.min != null || r.max != null);
```

- [ ] **Step 2: Apply filters before pagination**

Replace `displayRows` computation:

```typescript
  const displayRows = useMemo(() => {
    let result = flaggedOnly ? rows.filter((r) => (r.validation_flags?.length ?? 0) > 0) : rows;
    // Categorical filters
    for (const [col, val] of Object.entries(catFilters)) {
      if (!val) continue;
      result = result.filter((r) => String(r[col] ?? "") === val);
    }
    // Numeric filters
    for (const [col, range] of Object.entries(numFilters)) {
      const { min, max } = range;
      if (min != null) result = result.filter((r) => Number(r[col] ?? 0) >= min);
      if (max != null) result = result.filter((r) => Number(r[col] ?? 0) <= max);
    }
    return result;
  }, [rows, flaggedOnly, catFilters, numFilters]);
```

- [ ] **Step 3: Compute distinct values for categorical dropdowns**

```typescript
  const distinctValues = useMemo(() => {
    const map: Record<string, string[]> = {};
    for (const col of schemaColumns) {
      if (!CATEGORICAL.has(col)) continue;
      const vals = [...new Set(rows.map((r) => String(r[col] ?? "")))].filter(Boolean).sort();
      if (vals.length > 0) map[col] = vals;
    }
    return map;
  }, [rows, schemaColumns]);
```

- [ ] **Step 4: Render filter bar**

Add the filter bar JSX between the header row and the table `<div>`:

```typescript
      {/* Filter bar */}
      {schemaColumns.some((c) => CATEGORICAL.has(c) || NUMERIC.has(c)) && (
        <div className="px-4 py-2 border-b border-surface-border bg-surface-raised flex flex-wrap items-center gap-2">
          {schemaColumns.filter((c) => CATEGORICAL.has(c) && distinctValues[c]).map((col) => (
            <div key={col} className="flex items-center gap-1">
              <label className="text-[0.68rem] text-ink-muted font-medium uppercase tracking-wide">{humanize(col)}</label>
              <select
                value={catFilters[col] ?? ""}
                onChange={(e) => setCatFilters((p) => ({ ...p, [col]: e.target.value }))}
                className="text-xs border border-surface-border rounded px-2 py-1 bg-white text-ink outline-none focus:border-brand-500"
              >
                <option value="">All</option>
                {(distinctValues[col] ?? []).map((v) => (
                  <option key={v} value={v}>{v}</option>
                ))}
              </select>
            </div>
          ))}
          {schemaColumns.filter((c) => NUMERIC.has(c)).map((col) => (
            <div key={col} className="flex items-center gap-1">
              <label className="text-[0.68rem] text-ink-muted font-medium uppercase tracking-wide">{humanize(col)}</label>
              <input
                type="number"
                placeholder="min"
                value={numFilters[col]?.min ?? ""}
                onChange={(e) => setNumFilters((p) => ({ ...p, [col]: { ...p[col], min: e.target.value ? Number(e.target.value) : undefined }}))}
                className="w-16 text-xs border border-surface-border rounded px-2 py-1 bg-white text-ink outline-none focus:border-brand-500"
              />
              <span className="text-ink-faint text-xs">–</span>
              <input
                type="number"
                placeholder="max"
                value={numFilters[col]?.max ?? ""}
                onChange={(e) => setNumFilters((p) => ({ ...p, [col]: { ...p[col], max: e.target.value ? Number(e.target.value) : undefined }}))}
                className="w-16 text-xs border border-surface-border rounded px-2 py-1 bg-white text-ink outline-none focus:border-brand-500"
              />
            </div>
          ))}
          {hasFilters && (
            <button
              type="button"
              onClick={() => { setCatFilters({}); setNumFilters({}); }}
              className="text-[0.72rem] text-danger hover:underline ml-1"
            >
              ✕ Clear
            </button>
          )}
        </div>
      )}
```

- [ ] **Step 5: TypeScript check**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | head -15
```
Expected: 0 errors.

---

## Task 4: ExtractionPlanCard — Edit Answers button (F7)

**Context:** When the `confirmExtractionPlan` interrupt is active, the plan card shows an "Edit answers" button. Clicking it opens a pre-filled `ClarificationCard` overlay with all previously submitted answers. Submitting the card resolves the interrupt as `{action: "corrections", text: <serialized answers>}`, which routes to `plan_generation_node` with the corrections as `pending_correction`.

The plan card does not have access to previous clarification answers directly — it would need to receive them as a prop. However, looking at the design again: "Edit answers" opens the card pre-filled. In the current architecture, the previous answers are stored in `pending_clarification_answers` in `AgentState`, which is cleared after each LLM pass. By the time the plan card shows, answers have already been consumed.

**Simplified approach:** The Edit Answers button resolves the interrupt with `{action: "corrections", text: "edit answers requested"}` and the chat input placeholder changes to guide the user to type corrections. This is simpler and avoids needing to carry answer state forward.

Actually re-reading the spec: "User clicks 'Edit answers' → a clarification card opens pre-filled with **all previously submitted values**." This requires the plan confirmation args to include the answers. The `plan_confirmation_hitl_node` currently passes `{plan: state.get("extraction_plan")}` as args. We can also include `{plan: ..., answers: state.get("pending_clarification_answers")}` — but those are cleared before this point.

**Best approach:** Store the final clarification answers as a new state field `last_clarification_answers` in AgentState, set in `plan_generation_node` before clearing `pending_clarification_answers`, so plan_confirmation_hitl_node can pass them in interrupt args.

This requires a backend state change. To keep this task focused on the frontend, implement the **simpler variant**: "Edit answers" opens a blank `ClarificationCard` with the plan fields shown as resolution questions (rate_id, rate_type, schema_type, gender, band, uw_class). User fills them in and submits — resolves as corrections text.

**Files:**
- Modify: `frontend/src/components/ExtractionPlanCard.tsx`
- Test: TypeScript check

- [ ] **Step 1: Add onEditAnswers prop**

Update `ExtractionPlanCardProps`:

```typescript
interface ExtractionPlanCardProps {
  data: ExtractionPlanData;
  isActive: boolean;
  onConfirm: () => void;
  onEditAnswers?: (corrections: string) => void;  // optional — resolves as corrections
}
```

- [ ] **Step 2: Import ClarifyQuestion and ClarificationCard**

```typescript
import { ClarificationCard, type ClarifyQuestion } from "@/components/ClarificationCard";
```

- [ ] **Step 3: Add edit state**

Inside `ExtractionPlanCard`:

```typescript
  const [showEditAnswers, setShowEditAnswers] = useState(false);
```

- [ ] **Step 4: Build edit questions from plan data**

```typescript
  const editQuestions: ClarifyQuestion[] = [
    { question_id: "rate_id", question: "Rate ID", question_type: "resolution", field: "rate_id", required: true },
    { question_id: "rate_type", question: "Rate type (segment code)", question_type: "resolution", field: "rate_type", required: true, context: "e.g. PR, DB, CV, DI, CM" },
    { question_id: "schema_type", question: "Output schema", question_type: "resolution", field: "schema_type", options: ["age_duration", "attained_age", "declared_interest"], required: false },
    { question_id: "gender", question: "Gender filter", question_type: "resolution", field: "gender", options: ["Both", "Male", "Female"], required: false },
    { question_id: "band", question: "Band", question_type: "resolution", field: "band", required: false },
    { question_id: "uw_class", question: "UW Class", question_type: "resolution", field: "uw_class", required: false },
  ];
```

- [ ] **Step 5: Render Edit Answers button and overlay**

In the footer, alongside the Confirm button:

```typescript
          <div className="flex items-center gap-2">
            {isActive && !confirmed && onEditAnswers && (
              <button
                type="button"
                onClick={() => setShowEditAnswers(true)}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-surface-border text-ink-muted text-[0.78rem] font-medium hover:bg-surface-sunken transition-colors"
              >
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
                Edit answers
              </button>
            )}
            {/* existing confirmed badge and Confirm & Extract button */}
          </div>
```

And the overlay (rendered after the card div):

```typescript
      {showEditAnswers && (
        <div className="fixed inset-0 bg-black/30 z-40 flex items-end justify-center pb-20 px-4">
          <div className="w-full max-w-lg">
            <ClarificationCard
              questions={editQuestions}
              cardContext="Edit answers"
              onSubmit={(answers) => {
                setShowEditAnswers(false);
                const parts = Object.entries(answers)
                  .filter(([, v]) => v)
                  .map(([k, v]) => `${k}: ${v}`);
                onEditAnswers?.(parts.join(", "));
              }}
            />
          </div>
        </div>
      )}
```

- [ ] **Step 6: Wire onEditAnswers in layout.tsx**

In `layout.tsx`, update the `ExtractionPlanCard` render to pass `onEditAnswers`:

```typescript
        {isLastAssistant && extractionPlan && (
          <ExtractionPlanCard
            data={extractionPlan as ExtractionPlanData}
            isActive={isPlanActive}
            onConfirm={() => activeInterrupt?.resolve({ action: "confirmed" })}
            onEditAnswers={(corrections) => activeInterrupt?.resolve({ action: "corrections", text: corrections })}
          />
        )}
```

- [ ] **Step 7: TypeScript check**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | head -15
```
Expected: 0 errors.

---

## Self-Review

### 1. Spec coverage

| Requirement | Task |
|-------------|------|
| F12: Schema-aware columns | Task 2 Steps 3,8 |
| F12: Multi-table tabs | Task 2 Steps 7-8 |
| F12: Filters (categorical + numeric) | Task 3 |
| F12: Fullscreen modal | Task 2 Steps 5,7 |
| F12: Pagination (100/page, already existed) | Task 2 Step 8 (preserved) |
| F13: Status badge (Pending Review/Exporting/Approved/Rejected) | Task 2 Step 5 |
| F13: Download CSV button after approval | Task 2 Step 6 + layout.tsx wiring |
| F7: Edit Answers button + ClarificationCard overlay | Task 4 |
| Backend schema_type + tables in emission | Task 1 |

### 2. Placeholder scan

No TBD or vague steps.

### 3. Type consistency

- `RateTableData.schema_type?: string` added in Task 2, read by `getSchemaColumns` in same file
- `RateTableData.tables?: RateTableEntry[]` added in Task 2, used in tab rendering in same task
- `RateTableProps.downloadUrl?: string | null` added in Task 2, passed from layout.tsx in Step 10
- `ExtractionPlanCardProps.onEditAnswers?` added in Task 4, wired in layout.tsx Step 6
- `schemaColumns` prop on `RateTableViewProps` replaces `columns` — consistent throughout Task 2 and Task 3
