"use client";

import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  flexRender,
  type SortingState,
  type ColumnDef,
} from "@tanstack/react-table";
import { useState, useMemo, useCallback, useEffect } from "react";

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

interface ValidationFlag { reason: string; severity: string; }
interface RateRow {
  rate_id?: string;
  provenance_id?: string | null;
  validation_flags?: ValidationFlag[];
  [key: string]: unknown;
}

// ── Schema column definitions ──────────────────────────────────────────────
const SCHEMA_COLUMNS: Record<string, string[]> = {
  age_duration:      ["rate_id","rate_type","age","gender","band","uw_class","duration","rate"],
  attained_age:      ["rate_id","rate_type","age","gender","band","uw_class","rate"],
  declared_interest: ["rate_id","rate_type","rule","effective_date","start_date",
                      "declared_rate","investment_code","rate_duration_period_code","duration","multiplier"],
};
const CATEGORICAL = new Set(["gender","uw_class","band","rate_type"]);
const NUMERIC     = new Set(["age","duration","rate","declared_rate","multiplier"]);

function getSchemaColumns(schemaType: string | undefined, available: string[]): string[] {
  const preferred = SCHEMA_COLUMNS[schemaType ?? "age_duration"] ?? SCHEMA_COLUMNS.age_duration;
  const set = new Set(available);
  return preferred.filter((c) => set.has(c));
}

function humanize(col: string): string {
  return col.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function SortIcon({ dir }: { dir: "asc" | "desc" | false }) {
  if (!dir) return (
    <svg className="w-3 h-3 text-ink-faint ml-1 opacity-0 group-hover:opacity-100" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M7 16V4m0 0L3 8m4-4l4 4m6 0v12m0 0l4-4m-4 4l-4-4" />
    </svg>
  );
  return (
    <svg className="w-3 h-3 text-brand-500 ml-1 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
      {dir === "asc"
        ? <path strokeLinecap="round" strokeLinejoin="round" d="M4.5 15.75l7.5-7.5 7.5 7.5" />
        : <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 8.25l-7.5 7.5-7.5-7.5" />}
    </svg>
  );
}

const PAGE_SIZE = 100;

// ── DownloadButton — silently refreshes expired S3 presigned URLs ──────────
function DownloadButton({ downloadUrl }: { downloadUrl: string }) {
  const [url, setUrl] = useState(downloadUrl);
  const [loading, setLoading] = useState(false);

  const handleClick = async (e: React.MouseEvent<HTMLAnchorElement>) => {
    // S3 presigned URLs embed X-Amz-Expires. We treat any URL older than 23h as
    // potentially expired and refresh it silently before starting the download.
    const createdAt = new URL(url).searchParams.get("X-Amz-Date");
    const ageMs = createdAt
      ? Date.now() - new Date(
          createdAt.replace(/^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z$/, "$1-$2-$3T$4:$5:$6Z")
        ).getTime()
      : Infinity;

    if (ageMs < 23 * 60 * 60 * 1000) return; // still fresh — let the default <a> download proceed

    e.preventDefault();
    setLoading(true);
    try {
      const s3Key = new URL(url).pathname.slice(1); // strip leading /
      const res = await fetch("/api/refresh-download-url", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ s3Key }),
      });
      const data = await res.json();
      const fresh = data.download_url ?? url;
      setUrl(fresh);
      window.location.href = fresh;
    } catch {
      window.location.href = url; // fallback: try original
    } finally {
      setLoading(false);
    }
  };

  return (
    <a
      href={url}
      download
      onClick={handleClick}
      className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-success text-white text-[0.8rem] font-semibold hover:bg-green-700 transition-colors"
      style={{ opacity: loading ? 0.7 : 1, pointerEvents: loading ? "none" : "auto" }}
    >
      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}>
        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
        <polyline points="7 10 12 15 17 10"/>
        <line x1="12" y1="15" x2="12" y2="3"/>
      </svg>
      {loading ? "Refreshing…" : "Download LifePRO CSV"}
    </a>
  );
}

// ── RateTableView ──────────────────────────────────────────────────────────
interface RateTableViewProps {
  rows: RateRow[];
  schemaColumns: string[];
  flaggedCount: number;
  totalRows: number;
  onCellClick: (provenanceId: string) => void;
  isActive: boolean;
  approved: boolean;
  rejected: boolean;
  onApprove: () => void;
  onReject: (feedback: string) => void;
  downloadUrl?: string | null;
  onExpandToggle: () => void;
  isFullscreen: boolean;
}

function RateTableView({
  rows, schemaColumns, flaggedCount, totalRows, onCellClick,
  isActive, approved, rejected, onApprove, onReject,
  downloadUrl, onExpandToggle, isFullscreen,
}: RateTableViewProps) {
  const [sorting, setSorting] = useState<SortingState>([]);
  const [flaggedOnly, setFlaggedOnly] = useState(false);
  const [page, setPage] = useState(0);
  const [rejectionOpen, setRejectionOpen] = useState(false);
  const [feedbackText, setFeedbackText] = useState("");
  const [catFilters, setCatFilters] = useState<Record<string, string>>({});
  const [numFilters, setNumFilters] = useState<Record<string, { min?: number; max?: number }>>({});

  const hasFilters = Object.values(catFilters).some(Boolean) ||
    Object.values(numFilters).some((r) => r.min != null || r.max != null);

  const distinctValues = useMemo(() => {
    const map: Record<string, string[]> = {};
    for (const col of schemaColumns) {
      if (!CATEGORICAL.has(col)) continue;
      const vals = [...new Set(rows.map((r) => String(r[col] ?? "")))].filter(Boolean).sort();
      if (vals.length > 1) map[col] = vals; // only show filter if >1 distinct value
    }
    return map;
  }, [rows, schemaColumns]);

  const displayRows = useMemo(() => {
    let result = flaggedOnly ? rows.filter((r) => (r.validation_flags?.length ?? 0) > 0) : rows;
    for (const [col, val] of Object.entries(catFilters)) {
      if (!val) continue;
      result = result.filter((r) => String(r[col] ?? "") === val);
    }
    for (const [col, range] of Object.entries(numFilters)) {
      if (range.min != null) result = result.filter((r) => Number(r[col] ?? 0) >= range.min!);
      if (range.max != null) result = result.filter((r) => Number(r[col] ?? 0) <= range.max!);
    }
    return result;
  }, [rows, flaggedOnly, catFilters, numFilters]);

  const totalPages = Math.max(1, Math.ceil(displayRows.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages - 1);
  const pagedRows = useMemo(
    () => displayRows.slice(safePage * PAGE_SIZE, (safePage + 1) * PAGE_SIZE),
    [displayRows, safePage]
  );

  const columnDefs = useMemo<ColumnDef<RateRow>[]>(
    () => schemaColumns.map((col) => ({
      accessorKey: col,
      header: humanize(col),
      cell: ({ row, getValue }) => {
        const provenanceId = row.original.provenance_id;
        const val = getValue<unknown>();
        const cellStr = val == null ? "—" : String(val);
        if (!provenanceId) return <span className="font-mono text-xs">{cellStr}</span>;
        return (
          <button
            className="group/cell flex items-center gap-1 font-mono text-xs text-ink hover:text-brand-600 transition-colors text-left"
            onClick={() => onCellClick(provenanceId)}
            title="Click to see source location"
          >
            {cellStr}
            <svg className="w-3 h-3 text-ink-faint group-hover/cell:text-brand-500 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              <path strokeLinecap="round" strokeLinejoin="round" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
            </svg>
          </button>
        );
      },
    })),
    [schemaColumns, onCellClick]
  );

  const table = useReactTable({
    data: pagedRows,
    columns: columnDefs,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  const buttonsDisabled = !isActive || approved || rejected;

  // Status badge
  const statusBadge = approved
    ? <span className="badge bg-success/10 border-success/30 text-success text-[0.72rem]">✓ Approved</span>
    : rejected
    ? <span className="badge bg-danger/10 border-danger/20 text-danger text-[0.72rem]">✕ Rejected</span>
    : isActive
    ? <span className="badge bg-warning/10 border-warning/30 text-warning text-[0.72rem] animate-pulse">● Pending Review</span>
    : <span className="badge bg-surface-sunken border-surface-border text-ink-faint text-[0.65rem]">Superseded</span>;

  return (
    <div className={`rounded-lg border border-surface-border bg-white overflow-hidden max-w-full flex flex-col ${isFullscreen ? "" : "animate-fade-up"}`}>
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-surface-border">
        <div className="flex items-center gap-3">
          <h3 className="font-medium text-ink text-sm" style={{ letterSpacing: "-0.01em" }}>Extracted Rates</h3>
          {statusBadge}
          <span className="badge bg-surface-sunken border-surface-border text-ink-muted font-mono text-[0.68rem]">
            {displayRows.length} / {totalRows} rows
          </span>
          {flaggedCount > 0 && (
            <span className="badge bg-danger/10 border-danger/20 text-danger text-[0.68rem]">{flaggedCount} flagged</span>
          )}
        </div>
        <div className="flex items-center gap-2">
          {flaggedCount > 0 && (
            <button
              onClick={() => { setFlaggedOnly((v) => !v); setPage(0); }}
              className={`text-xs px-2.5 py-1 rounded-lg border transition-all font-medium ${
                flaggedOnly ? "bg-danger/10 border-danger/30 text-danger" : "border-surface-border text-ink-muted hover:border-danger/30 hover:text-danger"
              }`}
            >
              {flaggedOnly ? "Show all" : "Flagged only"}
            </button>
          )}
          <button
            onClick={onExpandToggle}
            className="p-1.5 rounded text-ink-faint hover:text-ink hover:bg-surface-sunken transition-colors"
            title={isFullscreen ? "Close fullscreen" : "Fullscreen"}
          >
            {isFullscreen
              ? <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}><path d="M8 3v3a2 2 0 0 1-2 2H3m18 0h-3a2 2 0 0 1-2-2V3m0 18v-3a2 2 0 0 1 2-2h3M3 16h3a2 2 0 0 1 2 2v3"/></svg>
              : <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}><path d="M8 3H5a2 2 0 0 0-2 2v3m18 0V5a2 2 0 0 0-2-2h-3m0 18h3a2 2 0 0 0 2-2v-3M3 16v3a2 2 0 0 0 2 2h3"/></svg>
            }
          </button>
        </div>
      </div>

      {/* Filter bar */}
      {schemaColumns.some((c) => (CATEGORICAL.has(c) && distinctValues[c]) || NUMERIC.has(c)) && (
        <div className="px-4 py-2 border-b border-surface-border bg-surface-raised flex flex-wrap items-center gap-x-3 gap-y-1.5">
          {schemaColumns.filter((c) => CATEGORICAL.has(c) && distinctValues[c]).map((col) => (
            <div key={col} className="flex items-center gap-1.5">
              <label className="text-[0.65rem] text-ink-muted font-semibold uppercase tracking-wide">{humanize(col)}</label>
              <select
                value={catFilters[col] ?? ""}
                onChange={(e) => { setCatFilters((p) => ({ ...p, [col]: e.target.value })); setPage(0); }}
                className="text-xs border border-surface-border rounded px-2 py-0.5 bg-white text-ink outline-none focus:border-brand-500"
              >
                <option value="">All</option>
                {(distinctValues[col] ?? []).map((v) => <option key={v} value={v}>{v}</option>)}
              </select>
            </div>
          ))}
          {schemaColumns.filter((c) => NUMERIC.has(c)).map((col) => (
            <div key={col} className="flex items-center gap-1">
              <label className="text-[0.65rem] text-ink-muted font-semibold uppercase tracking-wide">{humanize(col)}</label>
              <input type="number" placeholder="min" value={numFilters[col]?.min ?? ""}
                onChange={(e) => { setNumFilters((p) => ({ ...p, [col]: { ...p[col], min: e.target.value ? Number(e.target.value) : undefined }})); setPage(0); }}
                className="w-14 text-xs border border-surface-border rounded px-1.5 py-0.5 bg-white text-ink outline-none focus:border-brand-500" />
              <span className="text-ink-faint text-xs">–</span>
              <input type="number" placeholder="max" value={numFilters[col]?.max ?? ""}
                onChange={(e) => { setNumFilters((p) => ({ ...p, [col]: { ...p[col], max: e.target.value ? Number(e.target.value) : undefined }})); setPage(0); }}
                className="w-14 text-xs border border-surface-border rounded px-1.5 py-0.5 bg-white text-ink outline-none focus:border-brand-500" />
            </div>
          ))}
          {hasFilters && (
            <button type="button" onClick={() => { setCatFilters({}); setNumFilters({}); setPage(0); }}
              className="text-[0.72rem] text-danger hover:underline ml-1">✕ Clear</button>
          )}
        </div>
      )}

      {/* Table — bounded scroll region; header, filters, pagination, and footer stay outside */}
      <div className={`overflow-auto ${isFullscreen ? "max-h-[60vh]" : "max-h-[320px]"}`}>
        <table className="w-full text-sm">
          <thead className="bg-surface-raised border-b border-surface-border">
            {table.getHeaderGroups().map((hg) => (
              <tr key={hg.id}>
                {hg.headers.map((header) => (
                  <th key={header.id} className="group px-3 py-2.5 text-left text-xs font-medium text-ink-muted cursor-pointer select-none whitespace-nowrap hover:text-ink"
                    onClick={header.column.getToggleSortingHandler()}>
                    <div className="flex items-center">
                      {flexRender(header.column.columnDef.header, header.getContext())}
                      <SortIcon dir={header.column.getIsSorted()} />
                    </div>
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody className="divide-y divide-surface-border">
            {table.getRowModel().rows.map((row) => {
              const flags = row.original.validation_flags ?? [];
              const isFlagged = flags.length > 0;
              const flagTooltip = flags.map((f) => `${f.reason} (${f.severity})`).join(" · ");
              const visibleCells = row.getVisibleCells();
              return (
                <tr key={row.id} className={`transition-colors ${isFlagged ? "border-l-2 border-l-danger bg-danger/[0.03] hover:bg-danger/[0.06]" : "hover:bg-surface-raised"}`}>
                  {visibleCells.map((cell, ci) => (
                    <td key={cell.id} className="px-3 py-2 text-ink whitespace-nowrap">
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                      {isFlagged && ci === visibleCells.length - 1 && (
                        <span className="ml-2 badge bg-danger/10 border-danger/20 text-danger cursor-default" title={flagTooltip}>⚠ {flags.length}</span>
                      )}
                    </td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {displayRows.length === 0 && (
        <div className="py-8 text-center text-sm text-ink-muted">No rows match the current filters.</div>
      )}

      {totalPages > 1 && (
        <div className="flex items-center justify-between px-4 py-2 border-t border-surface-border text-xs text-ink-muted">
          <button className="btn-ghost py-1 px-2 disabled:opacity-40" disabled={safePage === 0} onClick={() => setPage(safePage - 1)}>← Prev</button>
          <span>Page {safePage + 1} of {totalPages} ({displayRows.length} rows)</span>
          <button className="btn-ghost py-1 px-2 disabled:opacity-40" disabled={safePage >= totalPages - 1} onClick={() => setPage(safePage + 1)}>Next →</button>
        </div>
      )}

      {/* Rejection panel */}
      {rejectionOpen && (
        <div className="px-4 py-3 border-t border-surface-border bg-danger/[0.03]">
          <p className="text-xs font-semibold text-ink mb-2">What needs to be corrected?</p>
          <textarea
            value={feedbackText}
            onChange={(e) => setFeedbackText(e.target.value)}
            className="w-full px-3 py-2 text-sm rounded-lg border border-surface-border bg-white text-ink outline-none resize-none min-h-[72px] focus:border-danger/60 box-border"
            placeholder="e.g. SMOKER_STATUS filter wasn't applied correctly…"
            rows={3}
          />
          <div className="flex justify-end gap-2 mt-2">
            <button className="text-xs text-ink-faint px-3 py-1.5 rounded-lg hover:bg-surface-sunken" onClick={() => setRejectionOpen(false)}>Cancel</button>
            <button
              className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-danger text-white text-xs font-semibold hover:bg-red-700"
              onClick={() => { onReject(feedbackText.trim() || "Re-extract with corrections."); setRejectionOpen(false); }}
            >
              <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
              Send feedback &amp; re-extract
            </button>
          </div>
        </div>
      )}

      {/* Footer */}
      <div className="flex items-center justify-between px-4 py-3 border-t border-surface-border">
        <span className="text-xs text-ink-faint">
          {approved && "Export complete."}
          {rejected && "Rejected — re-extraction requested."}
          {!approved && !rejected && isActive && "Review values — approve to export or reject to correct."}
        </span>
        <div className="flex items-center gap-2">
          {approved && downloadUrl && (
            <DownloadButton downloadUrl={downloadUrl} />
          )}
          {!approved && !rejected && (
            <>
              <button disabled={buttonsDisabled} onClick={() => setRejectionOpen((o) => !o)}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg border border-surface-border text-ink-muted text-[0.8rem] font-semibold hover:border-danger hover:text-danger hover:bg-danger/5 disabled:opacity-40 disabled:cursor-not-allowed">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}><path d="M10 15v4a3 3 0 0 0 3 3l4-9V2H5.72a2 2 0 0 0-2 1.7l-1.38 9a2 2 0 0 0 2 2.3H10z"/></svg>
                Reject
              </button>
              <button disabled={buttonsDisabled} onClick={onApprove}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-success text-white text-[0.8rem] font-semibold hover:bg-green-700 disabled:opacity-40 disabled:cursor-not-allowed">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}><polyline points="20 6 9 17 4 12"/></svg>
                Approve &amp; Export
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

// ── RateTable (outer — manages tabs, fullscreen, approved/rejected state) ──
interface RateTableProps {
  data: RateTableData;
  isActive: boolean;
  onApprove: () => void;
  onReject: (feedback: string) => void;
  downloadUrl?: string | null;
}

export function RateTable({ data, isActive, onApprove, onReject, downloadUrl }: RateTableProps) {
  const [activeTab, setActiveTab] = useState(0);
  const [fullscreen, setFullscreen] = useState(false);
  const [approved, setApproved] = useState(false);
  const [rejected, setRejected] = useState(false);

  // Close fullscreen on Escape
  useEffect(() => {
    if (!fullscreen) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setFullscreen(false); };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [fullscreen]);

  const handleCellClick = useCallback((provenanceId: string) => {
    window.dispatchEvent(new CustomEvent("requestSourcePreview", { detail: { provenanceId } }));
  }, []);

  const handleApprove = useCallback(() => { setApproved(true); onApprove(); }, [onApprove]);
  const handleReject  = useCallback((feedback: string) => { setRejected(true); onReject(feedback); }, [onReject]);

  if (!data.rows || data.rows.length === 0) return null;

  const tables = data.tables ?? [{
    table_id: 1,
    label: "Extracted Rates",
    row_count: data.rows.length,
    schema_type: data.schema_type,
    flagged_count: data.flagged_count,
  }];
  const safeTab = Math.min(activeTab, tables.length - 1);
  const currentTable = tables[safeTab];

  // Partition rows by tab (atoms appended sequentially during extraction)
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

  const tabs = tables.length > 1 ? (
    <div className="flex items-center gap-0 border-b border-surface-border">
      {tables.map((t, i) => (
        <button key={t.table_id} type="button"
          onClick={() => setActiveTab(i)}
          className={`px-4 py-2 text-[0.78rem] font-medium border-b-2 transition-colors -mb-px ${
            i === safeTab ? "border-brand-500 text-brand-600" : "border-transparent text-ink-muted hover:text-ink"
          }`}>
          {t.label}
          <span className="ml-1.5 text-[0.68rem] font-mono text-ink-faint">{t.row_count}</span>
        </button>
      ))}
    </div>
  ) : null;

  const view = (
    <RateTableView
      rows={tabRows}
      schemaColumns={schemaColumns}
      flaggedCount={currentTable.flagged_count}
      totalRows={currentTable.row_count}
      onCellClick={handleCellClick}
      isActive={isActive}
      approved={approved}
      rejected={rejected}
      onApprove={handleApprove}
      onReject={handleReject}
      downloadUrl={downloadUrl}
      onExpandToggle={() => setFullscreen((f) => !f)}
      isFullscreen={false}
    />
  );

  return (
    <div className="px-4 py-2">
      {tabs}
      {view}

      {fullscreen && (
        <div
          className="fixed inset-0 bg-black/45 z-50 flex items-start justify-center p-6 box-border overflow-auto"
          onClick={(e) => { if (e.target === e.currentTarget) setFullscreen(false); }}
        >
          <div className="bg-white rounded-xl border border-surface-border shadow-2xl w-full max-w-5xl overflow-hidden"
            onClick={(e) => e.stopPropagation()}>
            {tabs}
            <RateTableView
              rows={tabRows}
              schemaColumns={schemaColumns}
              flaggedCount={currentTable.flagged_count}
              totalRows={currentTable.row_count}
              onCellClick={handleCellClick}
              isActive={isActive}
              approved={approved}
              rejected={rejected}
              onApprove={handleApprove}
              onReject={handleReject}
              downloadUrl={downloadUrl}
              onExpandToggle={() => setFullscreen(false)}
              isFullscreen={true}
            />
          </div>
        </div>
      )}
    </div>
  );
}
