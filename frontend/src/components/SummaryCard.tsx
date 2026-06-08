"use client";

export interface SummaryCardData {
  doc_name: string;
  page_count: number;
  table_count: number;
  sheet_names?: string[];
  table_summaries?: Array<{
    table_index: number;
    page: number;
    rows: number;
    columns: number;
    headers: string[];
  }>;
  rate_types: string[];
}

function ExtBadge({ name }: { name: string }) {
  const ext = name.split(".").pop()?.toLowerCase() ?? "";
  const isPdf  = ext === "pdf";
  const isXlsx = ext === "xlsx" || ext === "xls";
  const bg = isPdf ? "bg-[#e53935]" : isXlsx ? "bg-[#217346]" : "bg-ink-muted";
  const label = isPdf ? "PDF" : isXlsx ? "XLS" : ext.toUpperCase();
  return (
    <span className={`${bg} text-white font-mono text-[0.6rem] font-bold rounded px-1 py-px shrink-0`}>
      {label}
    </span>
  );
}

export function SummaryCard({ data }: { data: SummaryCardData }) {
  const ext = data.doc_name.split(".").pop()?.toLowerCase() ?? "";
  const isPdf  = ext === "pdf";
  const isXlsx = ext === "xlsx" || ext === "xls";
  const accentColor = isPdf ? "#e53935" : isXlsx ? "#217346" : "var(--surface-border)";

  return (
    <div
      className="rounded-lg border border-surface-border bg-white px-4 py-3.5 min-w-[220px] max-w-[280px] flex-1 animate-fade-up my-1"
      style={{ borderTop: `3px solid ${accentColor}` }}
    >
      {/* File name + ext badge */}
      <div className="flex items-center gap-2 mb-2.5 min-w-0">
        <ExtBadge name={data.doc_name} />
        <span className="text-sm font-semibold text-ink truncate leading-snug">{data.doc_name}</span>
      </div>

      {/* Metadata grid */}
      <dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs mb-2.5">
        {data.page_count > 0 && (
          <>
            <dt className="text-ink-muted">Pages</dt>
            <dd className="font-semibold text-ink font-mono">{data.page_count}</dd>
          </>
        )}
        <dt className="text-ink-muted">{data.sheet_names?.length ? "Sheets" : "Tables found"}</dt>
        <dd className="font-semibold text-ink font-mono">{data.sheet_names?.length ?? data.table_count}</dd>
      </dl>

      {/* Sheet chips */}
      {data.sheet_names && data.sheet_names.length > 0 && (
        <div className="mb-2">
          <p className="text-[0.68rem] font-bold uppercase tracking-widest text-ink-faint mb-1">Sheets found</p>
          <div className="flex flex-wrap gap-1">
            {data.sheet_names.map((name) => (
              <span
                key={name}
                className="font-mono text-[0.68rem] px-1.5 py-px rounded bg-surface-sunken border border-surface-border text-ink-muted"
              >
                {name}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Table summary rows */}
      {data.table_summaries && data.table_summaries.length > 0 && (
        <div>
          <p className="text-[0.68rem] font-bold uppercase tracking-widest text-ink-faint mb-1">Tables found</p>
          <div className="flex flex-col gap-1">
            {data.table_summaries.map((t) => (
              <div
                key={t.table_index}
                className="text-[0.72rem] bg-surface-sunken border border-surface-border rounded px-2 py-1"
              >
                <span className="font-semibold text-ink">Table {t.table_index}</span>
                <span className="text-ink-muted"> · p{t.page} · {t.rows}r × {t.columns}c</span>
                {t.headers.length > 0 && (
                  <div className="mt-0.5 text-ink-faint font-mono text-[0.65rem] truncate">
                    {t.headers.slice(0, 6).join(" · ")}{t.headers.length > 6 ? " …" : ""}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export function SummaryCardsRow({ cards }: { cards: SummaryCardData[] }) {
  if (!cards.length) return null;
  return (
    <div className="flex flex-wrap gap-2.5 mb-5 animate-fade-up">
      {cards.map((c) => <SummaryCard key={c.doc_name} data={c} />)}
    </div>
  );
}
