"use client";

import { z } from "zod";

const SourcePreviewSchema = z.object({
  provenance_id: z.string(),
  source_type: z.enum(["pdf", "excel"]).nullable().optional(),
  source_file: z.string().nullable().optional(),
  confidence: z.number().nullable().optional(),
  page: z.number().nullable().optional(),
  bbox: z.array(z.number()).nullable().optional(),
  sheet: z.string().nullable().optional(),
  cell_ref: z.string().nullable().optional(),
  surrounding_range: z.array(z.array(z.unknown())).nullable().optional(),
});

export type SourcePreviewData = z.infer<typeof SourcePreviewSchema>;

function ConfidencePip({ value }: { value: number }) {
  const pct = Math.min(100, Math.max(0, value * 100));
  const color = pct >= 80 ? "bg-success" : pct >= 60 ? "bg-warning" : "bg-danger";
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 bg-surface-sunken rounded-full h-1 overflow-hidden">
        <div className={`h-1 rounded-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
      <span className={`text-xs font-mono font-semibold ${pct >= 80 ? "text-success" : pct >= 60 ? "text-warning" : "text-danger"}`}>
        {pct.toFixed(0)}%
      </span>
    </div>
  );
}

function MetaRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <>
      <dt className="text-ink-muted">{label}</dt>
      <dd className="text-ink">{value}</dd>
    </>
  );
}

function PdfPreview({ data }: { data: SourcePreviewData }) {
  return (
    <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2 text-sm">
      <MetaRow label="File" value={<span className="font-mono text-xs truncate block">{data.source_file}</span>} />
      <MetaRow label="Page" value={<span className="font-mono font-semibold">{data.page}</span>} />
      {data.bbox && (
        <MetaRow
          label="Bounding box"
          value={<span className="font-mono text-xs">[{data.bbox.map((v) => v.toFixed(1)).join(", ")}]</span>}
        />
      )}
      {data.confidence != null && (
        <>
          <dt className="text-ink-muted self-center">Confidence</dt>
          <dd><ConfidencePip value={data.confidence} /></dd>
        </>
      )}
    </dl>
  );
}

function ExcelPreview({ data }: { data: SourcePreviewData }) {
  return (
    <div className="flex flex-col gap-3">
      <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2 text-sm">
        <MetaRow label="File" value={<span className="font-mono text-xs truncate block">{data.source_file}</span>} />
        <MetaRow label="Sheet" value={<span className="font-mono">{data.sheet}</span>} />
        <MetaRow label="Cell" value={<span className="font-mono font-bold text-brand-600">{data.cell_ref}</span>} />
        {data.confidence != null && (
          <>
            <dt className="text-ink-muted self-center">Confidence</dt>
            <dd><ConfidencePip value={data.confidence} /></dd>
          </>
        )}
      </dl>

      {data.surrounding_range && data.surrounding_range.length > 0 && (
        <div className="overflow-x-auto rounded-lg border border-surface-border">
          <table className="text-xs border-collapse w-full">
            <tbody>
              {data.surrounding_range.map((row, ri) => (
                <tr key={ri}>
                  {(row as unknown[]).map((cell, ci) => {
                    const isSource =
                      ri === Math.floor(data.surrounding_range!.length / 2) &&
                      ci === Math.floor((row as unknown[]).length / 2);
                    return (
                      <td
                        key={ci}
                        className={`border border-surface-border px-2 py-1.5 text-center ${
                          isSource
                            ? "bg-warning/20 font-bold text-ink ring-1 ring-inset ring-warning/50"
                            : "bg-white text-ink-muted"
                        }`}
                      >
                        {cell == null ? "" : String(cell)}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export function SourcePreviewView({ data }: { data: SourcePreviewData }) {
  const missing = !data.source_type || (data.bbox == null && data.cell_ref == null);

  const typeLabel = data.source_type === "pdf" ? "PDF" : data.source_type === "excel" ? "Excel" : null;
  const typeColor = data.source_type === "pdf"
    ? "bg-danger/10 border-danger/20 text-danger"
    : "bg-success/10 border-success/30 text-success";

  return (
    <div className="rounded-xl border border-surface-border bg-white p-4 shadow-sm max-w-sm animate-fade-up">
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-semibold text-ink text-sm">Source</h3>
        {typeLabel && (
          <span className={`badge ${typeColor}`}>{typeLabel}</span>
        )}
      </div>

      {missing ? (
        <p className="text-sm text-ink-muted italic">Source reference unavailable for this cell.</p>
      ) : data.source_type === "pdf" ? (
        <PdfPreview data={data} />
      ) : (
        <ExcelPreview data={data} />
      )}
    </div>
  );
}

export function SourcePreview() {
  return null;
}
