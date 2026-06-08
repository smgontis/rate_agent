"use client";

import { useState } from "react";

export interface PlanTable {
  table_id: string | number;
  format_name?: string;
  rate_type?: string;
  source_ref?: string;
  column_assignments?: Record<string | number, string>;
  column_mappings?: Record<string, string>;
  /** 0–1 or 0–100 */
  confidence?: number;
  needs_clarification?: boolean;
}

export interface ClarificationAnswer {
  question: string;
  answer: string;
}

export interface PlanCardProps {
  tables: PlanTable[];
  description?: string;
  clarificationAnswers?: ClarificationAnswer[];
  onConfirm: () => void;
  confirmedLabel?: string;
}

function confLabel(raw: number | undefined): string | null {
  if (raw == null) return null;
  const pct = raw <= 1 ? Math.round(raw * 100) : Math.round(raw);
  const tier = pct >= 80 ? "High" : pct >= 60 ? "Medium" : "Low";
  return `${tier} confidence · ${pct}%`;
}

/** ChevronsUpDown — two stacked chevrons, same as lucide-react ChevronsUpDownIcon */
function ChevronsUpDown() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
      <path d="M7 15l5 5 5-5M7 9l5-5 5 5" />
    </svg>
  );
}

export function PlanCard({
  tables,
  description,
  clarificationAnswers,
  onConfirm,
  confirmedLabel = "Plan confirmed",
}: PlanCardProps) {
  const [open, setOpen] = useState(true);
  const [confirmed, setConfirmed] = useState(false);

  return (
    /* Card: rounded-lg border shadow-none bg-card */
    <div
      className="rounded-lg border border-surface-border bg-white overflow-hidden mb-5 animate-fade-up"
      style={{ maxWidth: "560px" }}
    >
      {/* Header: p-6 flex items-start justify-between */}
      <div className="flex items-start justify-between p-6 gap-2">
        <div className="flex-1 min-w-0 space-y-1.5">
          {/* CardTitle: text-2xl font-semibold leading-none tracking-tight */}
          <h3 className="text-2xl font-semibold leading-none tracking-tight text-ink">
            Extraction Plan
          </h3>
          {/* CardDescription: text-sm text-muted-foreground */}
          {description && (
            <p className="text-sm text-ink-muted leading-relaxed">{description}</p>
          )}
        </div>

        {/* PlanTrigger: size-8 ghost icon button */}
        <button
          type="button"
          onClick={() => setOpen(o => !o)}
          className="w-8 h-8 flex items-center justify-center rounded-md shrink-0 text-ink-muted transition-colors hover:bg-surface-sunken hover:text-ink"
          aria-label={open ? "Collapse plan" : "Expand plan"}
        >
          <ChevronsUpDown />
          <span className="sr-only">Toggle plan</span>
        </button>
      </div>

      {/* CollapsibleContent → CardContent: p-6 pt-0 */}
      {open && (
        <div className="px-6 pb-6 text-sm leading-relaxed space-y-5">

          {/* Clarification answers */}
          {clarificationAnswers && clarificationAnswers.length > 0 && (
            <div>
              <h4 className="font-semibold text-ink mb-2">Clarification answers</h4>
              <ul className="space-y-1">
                {clarificationAnswers.map((qa, i) => (
                  <li key={i} className="text-ink-muted">
                    {qa.question}{" "}
                    <span className="text-ink font-medium">{qa.answer}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Tables */}
          <div>
            <h4 className="font-semibold text-ink mb-2">Tables to extract</h4>
            <ul className="space-y-4">
              {tables.map((t) => {
                const name = t.format_name || t.rate_type || `Table ${t.table_id}`;
                const mappings = Object.entries(t.column_assignments ?? t.column_mappings ?? {});
                const conf = confLabel(t.confidence);
                return (
                  <li key={String(t.table_id)}>
                    <p className="font-semibold text-ink">
                      T{String(t.table_id).padStart(3, "0")} — {name}
                      {conf && (
                        <span className="ml-2 font-normal text-xs text-ink-muted">({conf})</span>
                      )}
                    </p>
                    {t.source_ref && (
                      <p className="text-xs text-ink-faint mt-0.5 mb-1">{t.source_ref}</p>
                    )}
                    {mappings.length > 0 && (
                      <ul className="pl-3.5 mt-1 space-y-0.5">
                        {mappings.map(([src, dst]) => (
                          <li key={String(src)} className="text-ink-muted">
                            <code className="font-mono text-[0.8rem] text-ink">{src}</code>
                            {" → "}
                            <code className="font-mono text-[0.8rem] text-ink">{dst}</code>
                          </li>
                        ))}
                      </ul>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>

        </div>
      )}

      {/* CardFooter: p-6 pt-0 — flat bg, no border */}
      <div className="flex items-center justify-between px-6 pb-6 gap-3">
        <span className="text-xs text-ink-faint">
          Need changes? Send a correction via chat, then confirm.
        </span>
        <div className="flex items-center gap-2 shrink-0">
          {confirmed && (
            <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-surface-border text-xs text-ink-muted">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <polyline points="20 6 9 17 4 12" />
              </svg>
              {confirmedLabel}
            </span>
          )}
          <button
            type="button"
            onClick={() => { setConfirmed(true); onConfirm(); }}
            disabled={confirmed}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-[0.8rem] font-semibold text-white transition-colors disabled:cursor-default"
            style={{
              background: confirmed ? "var(--success)" : "var(--exl-midnight)",
              letterSpacing: "var(--letter-spacing)",
              pointerEvents: confirmed ? "none" : "auto",
            }}
          >
            {confirmed ? (
              <>
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                  <polyline points="20 6 9 17 4 12" />
                </svg>
                Confirmed
              </>
            ) : (
              <>
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                  <polyline points="9 11 12 14 22 4" />
                  <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" />
                </svg>
                Confirm &amp; Extract
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
