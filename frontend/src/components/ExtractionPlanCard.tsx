"use client";

import { useState, useEffect, useCallback } from "react";
import { ClarificationCard, type ClarifyQuestion } from "@/components/ClarificationCard";

export interface ExtractionPlanData {
  tables: Array<{
    table_id: string | number;
    rate_type: string;
    format_name?: string;
    column_assignments?: Record<string | number, string>;
    column_mappings?: Record<string, string>;
    confidence?: number;
    needs_clarification?: boolean;
  }>;
  plan_description?: string;
  total_tables?: number;
}

export interface RateTableData {
  rows: Array<Record<string, unknown>>;
  columns: string[];
  flagged_count: number;
  total_rows: number;
}

function confBadge(confidence: number | undefined) {
  if (confidence == null) return null;
  const pct = confidence <= 1 ? Math.round(confidence * 100) : Math.round(confidence);
  const tier = pct >= 80 ? "High" : pct >= 60 ? "Medium" : "Low";
  const color =
    pct >= 80
      ? "bg-success/10 border-success/30 text-success"
      : pct >= 60
      ? "bg-warning/10 border-warning/30 text-warning"
      : "bg-danger/10 border-danger/20 text-danger";
  return (
    <span className={`badge text-[0.65rem] font-semibold ${color}`}>
      {tier} · {pct}%
    </span>
  );
}

function ExpandIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} aria-hidden="true">
      <path strokeLinecap="round" strokeLinejoin="round" d="M8 3H5a2 2 0 0 0-2 2v3m18 0V5a2 2 0 0 0-2-2h-3m0 18h3a2 2 0 0 0 2-2v-3M3 16v3a2 2 0 0 0 2 2h3" />
    </svg>
  );
}

function CheckIcon() {
  return (
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5} aria-hidden="true">
      <polyline points="20 6 9 17 4 12" />
    </svg>
  );
}

// Simple markdown renderer — bold, inline code, newlines only. No external deps.
function SimpleMarkdown({ text }: { text: string }) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`|\n)/g);
  return (
    <span>
      {parts.map((part, i) => {
        if (part.startsWith("**") && part.endsWith("**"))
          return <strong key={i}>{part.slice(2, -2)}</strong>;
        if (part.startsWith("`") && part.endsWith("`"))
          return <code key={i} className="font-mono text-[0.8rem] bg-surface-sunken border border-surface-border rounded px-1">{part.slice(1, -1)}</code>;
        if (part === "\n") return <br key={i} />;
        return <span key={i}>{part}</span>;
      })}
    </span>
  );
}

function PlanFullscreenModal({ data, onClose }: { data: ExtractionPlanData; onClose: () => void }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  const avgConf = data.tables.length
    ? data.tables.reduce((s, t) => s + (t.confidence ?? 0.9), 0) / data.tables.length
    : null;

  return (
    <div
      className="fixed inset-0 bg-black/45 z-50 flex items-start justify-center p-6 box-border"
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <div className="bg-white rounded-xl border border-surface-border shadow-2xl w-full max-w-2xl max-h-[calc(100vh-48px)] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-center gap-3 px-5 py-4 border-b border-surface-border shrink-0">
          <h2 className="text-sm font-semibold text-ink flex-1">Extraction Plan</h2>
          {avgConf != null && confBadge(avgConf)}
          <button
            onClick={onClose}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface-sunken border border-surface-border text-ink-muted text-xs font-medium hover:bg-surface-border transition-colors"
          >
            <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}><path d="M18 6L6 18M6 6l12 12"/></svg>
            Close
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 min-h-0 overflow-y-auto px-5 py-4 text-sm text-ink leading-relaxed">
          {data.plan_description ? (
            <SimpleMarkdown text={data.plan_description} />
          ) : (
            <p className="text-ink-muted italic">No plan description available.</p>
          )}
        </div>
      </div>
    </div>
  );
}

interface ExtractionPlanCardProps {
  data: ExtractionPlanData;
  isActive: boolean;
  onConfirm: () => void;
  onEditAnswers?: (corrections: string) => void;
}

export function ExtractionPlanCard({ data, isActive, onConfirm, onEditAnswers }: ExtractionPlanCardProps) {
  const [confirmed, setConfirmed] = useState(false);
  const [fullscreen, setFullscreen] = useState(false);
  const [showEditAnswers, setShowEditAnswers] = useState(false);

  // Extract known values from the plan so Edit answers is pre-filled.
  // Values come from the first table's constants (rate_id, band, uw_class, gender)
  // and table-level fields (rate_type, schema_type).
  const firstTable = data.tables[0] as (typeof data.tables[0] & {
    schema_type?: string;
    matrix_config?: { constants?: Record<string, string> };
    constants?: Record<string, string>;
  }) | undefined;
  const constants = firstTable?.matrix_config?.constants ?? firstTable?.constants ?? {};
  const priorValues: Record<string, string> = {
    rate_id:     String(constants.rate_id   ?? ""),
    rate_type:   String(firstTable?.rate_type ?? ""),
    schema_type: String(firstTable?.schema_type ?? ""),
    gender:      String(constants.gender    ?? ""),
    band:        String(constants.band      ?? ""),
    uw_class:    String(constants.uw_class  ?? ""),
  };

  function makeEditQuestion(
    id: string,
    question: string,
    opts?: { required?: boolean; context?: string; options?: string[] }
  ): ClarifyQuestion {
    const prior = priorValues[id];
    if (prior) {
      return {
        question_id: id, question, field: id,
        question_type: "confirmation",
        proposed_value: prior,
        required: opts?.required ?? false,
        context: opts?.context,
        options: opts?.options,
      };
    }
    return {
      question_id: id, question, field: id,
      question_type: "resolution",
      required: opts?.required ?? false,
      context: opts?.context,
      options: opts?.options,
    };
  }

  const editQuestions: ClarifyQuestion[] = [
    makeEditQuestion("rate_id",     "Rate ID",                  { required: true }),
    makeEditQuestion("rate_type",   "Rate type (segment code)", { required: true, context: "e.g. PR, DB, CV, DI, CM" }),
    makeEditQuestion("schema_type", "Output schema",            { options: ["age_duration","attained_age","declared_interest"] }),
    makeEditQuestion("gender",      "Gender filter",            { options: ["Both","Male","Female"] }),
    makeEditQuestion("band",        "Band"),
    makeEditQuestion("uw_class",    "UW Class"),
  ];

  // When interrupt goes away (isActive becomes false after confirm), lock the button.
  const handleConfirm = useCallback(() => {
    setConfirmed(true);
    onConfirm();
  }, [onConfirm]);

  const avgConf = data.tables.length
    ? data.tables.reduce((s, t) => s + (t.confidence ?? 0.9), 0) / data.tables.length
    : null;

  const buttonDisabled = confirmed || !isActive;

  return (
    <>
      <div className="mx-4 my-2 rounded-lg border border-surface-border bg-white overflow-hidden max-w-lg animate-fade-up">
        {/* Header */}
        <div className="flex items-center justify-between px-4 py-3 border-b border-surface-border">
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-semibold text-ink" style={{ letterSpacing: "-0.01em" }}>
              Extraction Plan
            </h3>
            {avgConf != null && confBadge(avgConf)}
            {!isActive && !confirmed && (
              <span className="badge bg-surface-sunken border-surface-border text-ink-faint text-[0.65rem]">Superseded</span>
            )}
          </div>
          <button
            onClick={() => setFullscreen(true)}
            className="p-1.5 rounded-lg text-ink-muted hover:bg-surface-sunken hover:text-ink transition-colors"
            title="Fullscreen"
          >
            <ExpandIcon />
          </button>
        </div>

        {/* Plan description */}
        <div className="px-4 py-3 text-sm text-ink leading-relaxed">
          {data.plan_description ? (
            <SimpleMarkdown text={data.plan_description} />
          ) : (
            <p className="text-ink-muted italic text-xs">
              {data.tables.length} table{data.tables.length !== 1 ? "s" : ""} identified.
            </p>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-4 py-3 border-t border-surface-border bg-surface-sunken">
          <span className="text-xs text-ink-faint">
            {isActive && !confirmed ? "Need changes? Type a correction in chat, then confirm." : ""}
          </span>
          <div className="flex items-center gap-2">
            {isActive && !confirmed && onEditAnswers && (
              <button
                type="button"
                onClick={() => setShowEditAnswers(true)}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-surface-border text-ink-muted text-[0.78rem] font-medium hover:bg-surface-sunken transition-colors"
              >
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}>
                  <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/>
                  <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/>
                </svg>
                Edit answers
              </button>
            )}
            {confirmed && (
              <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-surface-border text-xs text-ink-muted">
                <CheckIcon /> Plan confirmed
              </span>
            )}
            <button
              onClick={handleConfirm}
              disabled={buttonDisabled}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-[0.8rem] font-semibold text-white transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              style={{
                background: confirmed ? "var(--success)" : "var(--exl-midnight)",
                letterSpacing: "var(--letter-spacing)",
              }}
            >
              {confirmed ? (
                <><CheckIcon /> Confirmed</>
              ) : (
                <>
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5} aria-hidden="true">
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

      {fullscreen && (
        <PlanFullscreenModal data={data} onClose={() => setFullscreen(false)} />
      )}

      {showEditAnswers && (
        <div
          className="fixed inset-0 bg-black/30 z-40 flex items-end justify-center pb-20 px-4"
          onClick={(e) => { if (e.target === e.currentTarget) setShowEditAnswers(false); }}
        >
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
    </>
  );
}
