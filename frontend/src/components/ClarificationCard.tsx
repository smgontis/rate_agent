"use client";

import { useState, useRef } from "react";

export interface ClarifyQuestion {
  question_id: string;
  question: string;
  question_type?: "confirmation" | "resolution";
  field?: string;
  proposed_value?: string;
  required?: boolean;
  context?: string;
  options?: string[];
  table_id?: string;
}

interface ClarificationCardProps {
  questions: ClarifyQuestion[];
  cardContext?: string;
  onSubmit: (answers: Record<string, string>) => void;
}

type KVEntry = { key: string; val: string; type: "string" | "null" };

function KVBlock({ entries }: { entries: KVEntry[] }) {
  return (
    <div className="px-4 pt-2.5 pb-3.5" style={{ background: "#0F1117", borderTop: "1px solid rgba(255,255,255,0.06)" }}>
      <div className="grid gap-y-0.5 gap-x-3" style={{ gridTemplateColumns: "160px 1fr" }}>
        {entries.map((e, i) => (
          <>
            {i === 1 && (
              <div key={`sep-${i}`} className="col-span-2 h-px my-1" style={{ background: "rgba(255,255,255,0.07)" }} />
            )}
            <span key={`k-${i}`} className="font-mono text-[0.72rem] leading-7" style={{ color: "#7dd3fc" }}>{e.key}</span>
            <span key={`v-${i}`} className={`font-mono text-[0.72rem] leading-7 ${e.type === "null" ? "italic" : ""}`}
              style={{ color: e.type === "null" ? "#94a3b8" : "#86efac" }}>
              {e.type === "null" ? "null" : `"${e.val}"`}
            </span>
          </>
        ))}
      </div>
    </div>
  );
}

export function ClarificationCard({ questions, cardContext, onSubmit }: ClarificationCardProps) {
  const [submitted, setSubmitted] = useState(false);
  const [open, setOpen] = useState(false);
  const [selections, setSelections] = useState<Record<string, string>>({});
  const inputRefs = useRef<Record<string, HTMLInputElement | null>>({});
  const [kvEntries, setKvEntries] = useState<KVEntry[]>([]);
  // BUG-FIX: initialize mandatoryFilled correctly — if all required questions are
  // confirmations (have proposed_value), they are already "answered" by default.
  const [mandatoryFilled, setMandatoryFilled] = useState(() => {
    if (!questions.some((q) => q.required === true)) return true; // no mandatory
    return questions
      .filter((q) => q.required === true)
      .every((q) => q.question_type === "confirmation" && q.proposed_value !== undefined);
  });

  const hasMandatory = questions.some((q) => q.required === true);

  // F4: dynamic header
  const allConfirmations = questions.length > 0 && questions.every((q) => q.question_type === "confirmation");
  const headerText = allConfirmations ? "Confirm my plan" : "Clarification needed";

  // BUG-FIX: compute whether mandatory fields are filled for a given selections snapshot.
  // Extracted as a pure function so it can be used for initial state calculation.
  function computeMandatoryFilled(currentSelections: Record<string, string>): boolean {
    return questions
      .filter((q) => q.required === true)
      .every((q) => {
        const sel = currentSelections[q.question_id];
        if (q.question_type === "confirmation" && q.proposed_value !== undefined) {
          // Confirmation: unfilled means the proposed_value is accepted — always valid
          return true;
        }
        if (q.options) {
          if (!sel) return false;
          if (sel === "__other__") {
            return !!(inputRefs.current[`${q.question_id}-other`]?.value.trim());
          }
          return sel.length > 0;
        }
        return !!(inputRefs.current[q.question_id]?.value.trim());
      });
  }

  function checkMandatory() {
    setMandatoryFilled(computeMandatoryFilled(selections));
  }

  function pickOption(qid: string, val: string) {
    setSelections((prev) => {
      const next = { ...prev, [qid]: val };
      // Recompute mandatory after state update
      setTimeout(() => {
        setMandatoryFilled(
          questions
            .filter((q) => q.required === true)
            .every((q) => {
              const s = next[q.question_id];
              if (q.question_type === "confirmation" && q.proposed_value !== undefined) return true;
              if (q.options) {
                if (!s) return false;
                if (s === "__other__") return !!(inputRefs.current[`${q.question_id}-other`]?.value.trim());
                return s.length > 0;
              }
              return !!(inputRefs.current[q.question_id]?.value.trim());
            })
        );
      }, 0);
      return next;
    });
  }

  function buildAnswers(): Record<string, string> {
    const answers: Record<string, string> = {};
    questions.forEach(({ question_id, options, question_type, proposed_value }) => {
      const sel = selections[question_id];
      if (question_type === "confirmation" && proposed_value !== undefined) {
        if (sel === "__other__") {
          answers[question_id] = inputRefs.current[`${question_id}-other`]?.value.trim() || "";
        } else if (sel !== undefined) {
          answers[question_id] = sel;
        } else {
          answers[question_id] = proposed_value;
        }
      } else if (options) {
        if (sel?.toLowerCase() === "other") {
          answers[question_id] = inputRefs.current[`${question_id}-other`]?.value.trim() || "other";
        } else if (sel !== undefined && sel !== "") {
          answers[question_id] = sel;
        } else if (options.length > 0) {
          // No explicit selection — use the first option as the implicit default
          answers[question_id] = options[0];
        } else {
          answers[question_id] = "";
        }
      } else {
        answers[question_id] = inputRefs.current[question_id]?.value.trim() || "";
      }
    });
    return answers;
  }

  function handleSubmit(useDefaults = false) {
    const answers = useDefaults
      ? Object.fromEntries(questions.map((q) => [q.question_id, q.proposed_value ?? q.options?.[0] ?? ""]))
      : buildAnswers();
    const kv: KVEntry[] = Object.entries(answers).map(([k, v]) => ({
      key: k, val: v, type: v ? "string" : "null",
    }));
    setKvEntries(kv);
    setSubmitted(true);
    onSubmit(answers);
  }

  const canSubmit = !hasMandatory || mandatoryFilled;

  return (
    <div
      className="rounded-lg overflow-hidden mb-5 animate-fade-up flex flex-col"
      style={{ background: "var(--surface)", border: "1.5px solid #FCD34D", maxWidth: "540px", maxHeight: "70vh" }}
    >
      {/* Header */}
      <div
        className="flex items-center gap-2 px-4 py-2.5 transition-colors"
        style={{
          background: "rgba(253,230,138,0.22)",
          borderBottom: submitted && !open ? "1px solid transparent" : "1px solid #FDE68A",
          cursor: submitted ? "pointer" : "default",
          userSelect: submitted ? "none" : "auto",
        }}
        onClick={() => submitted && setOpen((o) => !o)}
      >
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#92400E" strokeWidth="2.5">
          <circle cx="12" cy="12" r="10" />
          <line x1="12" y1="8" x2="12" y2="12" />
          <line x1="12" y1="16" x2="12.01" y2="16" />
        </svg>
        <span className="text-[0.8rem] font-bold uppercase tracking-widest flex-1" style={{ color: "#92400E" }}>
          {headerText}
        </span>
        {cardContext && (
          <span className="font-mono text-[0.68rem] font-semibold rounded px-1.5 py-px" style={{ background: "rgba(146,64,14,0.12)", color: "#92400E" }}>
            {cardContext}
          </span>
        )}
        {submitted && (
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#92400E" strokeWidth="2.5"
            style={{ transition: "transform 0.18s", transform: open ? "rotate(180deg)" : "rotate(0deg)" }}>
            <polyline points="6 9 12 15 18 9" />
          </svg>
        )}
      </div>

      {/* Questions — scrollable so footer is always reachable */}
      {(!submitted || open) && (
        <div className="flex-1 overflow-y-auto" style={{ pointerEvents: submitted ? "none" : "auto", opacity: submitted ? 0.75 : 1 }}>
          {questions.map((q, i) => (
            <div
              key={q.question_id}
              className="px-4 py-3.5"
              style={{ borderBottom: i < questions.length - 1 ? "1px solid var(--surface-border)" : "none" }}
            >
              <p className="text-sm font-medium text-ink mb-1 leading-snug">
                {q.question}
                {q.required && <span className="ml-1 text-danger text-xs">*</span>}
                {q.table_id && <span className="ml-1 text-xs text-ink-faint">(Table {q.table_id})</span>}
              </p>
              {q.context && (
                <p className="text-[0.72rem] text-ink-faint italic mb-2">{q.context}</p>
              )}

              {/* F3: Confirmation widget */}
              {q.question_type === "confirmation" && q.proposed_value !== undefined ? (
                <div className="flex flex-wrap gap-1.5 mt-1.5">
                  {/* Proposed value pill — pre-selected by default */}
                  <button
                    type="button"
                    onClick={() => pickOption(q.question_id, q.proposed_value!)}
                    className="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-full text-[0.8rem] font-medium transition-all"
                    style={{
                      border: `1.5px solid ${(!selections[q.question_id] || selections[q.question_id] === q.proposed_value) ? "var(--exl-midnight)" : "var(--surface-border)"}`,
                      background: (!selections[q.question_id] || selections[q.question_id] === q.proposed_value) ? "var(--exl-midnight)" : "var(--surface)",
                      color: (!selections[q.question_id] || selections[q.question_id] === q.proposed_value) ? "#fff" : "var(--ink-muted)",
                    }}
                  >
                    {q.proposed_value} {(!selections[q.question_id] || selections[q.question_id] === q.proposed_value) ? "✓" : ""}
                  </button>
                  {/* Extra option pills */}
                  {q.options?.filter((o) => o !== q.proposed_value).map((opt) => (
                    <button
                      key={opt}
                      type="button"
                      onClick={() => pickOption(q.question_id, opt)}
                      className="inline-flex items-center px-3.5 py-1.5 rounded-full text-[0.8rem] font-medium transition-all"
                      style={{
                        border: `1.5px solid ${selections[q.question_id] === opt ? "var(--exl-midnight)" : "var(--surface-border)"}`,
                        background: selections[q.question_id] === opt ? "var(--exl-midnight)" : "var(--surface)",
                        color: selections[q.question_id] === opt ? "#fff" : "var(--ink-muted)",
                      }}
                    >
                      {opt}
                    </button>
                  ))}
                  {/* Other free-text override */}
                  <button
                    type="button"
                    onClick={() => pickOption(q.question_id, "__other__")}
                    className="inline-flex items-center px-3.5 py-1.5 rounded-full text-[0.8rem] font-medium transition-all"
                    style={{
                      border: `1.5px solid ${selections[q.question_id] === "__other__" ? "var(--exl-midnight)" : "var(--surface-border)"}`,
                      background: selections[q.question_id] === "__other__" ? "var(--exl-midnight)" : "var(--surface)",
                      color: selections[q.question_id] === "__other__" ? "#fff" : "var(--ink-muted)",
                    }}
                  >
                    Other…
                  </button>
                  {selections[q.question_id] === "__other__" && (
                    <input
                      ref={(el) => { inputRefs.current[`${q.question_id}-other`] = el; }}
                      type="text"
                      placeholder="Type a value…"
                      onChange={checkMandatory}
                      className="mt-2 w-full px-3 py-2 text-sm rounded border border-surface-border bg-surface-sunken text-ink outline-none focus:border-[var(--exl-midnight-70)]"
                      autoFocus
                    />
                  )}
                </div>
              ) : q.options ? (
                /* Resolution with known options — pill buttons */
                <div className="flex flex-wrap gap-1.5 mt-0.5">
                  {q.options.map((opt) => {
                    const isSelected = selections[q.question_id] === opt;
                    return (
                      <button
                        key={opt}
                        type="button"
                        onClick={() => pickOption(q.question_id, opt)}
                        className="inline-flex items-center px-3.5 py-1.5 rounded-full text-[0.8rem] font-medium transition-all"
                        style={{
                          border: `1.5px solid ${isSelected ? "var(--exl-midnight)" : "var(--surface-border)"}`,
                          background: isSelected ? "var(--exl-midnight)" : "var(--surface)",
                          color: isSelected ? "#fff" : "var(--ink-muted)",
                        }}
                      >
                        {opt}
                      </button>
                    );
                  })}
                  {selections[q.question_id]?.toLowerCase() === "other" && (
                    <input
                      ref={(el) => { inputRefs.current[`${q.question_id}-other`] = el; }}
                      type="text"
                      placeholder="Describe…"
                      onChange={checkMandatory}
                      className="mt-2 w-full px-3 py-2 text-sm rounded border border-surface-border bg-surface-sunken text-ink outline-none focus:border-[var(--exl-midnight-70)]"
                      autoFocus
                    />
                  )}
                </div>
              ) : (
                /* Resolution — free text input */
                <input
                  ref={(el) => { inputRefs.current[q.question_id] = el; }}
                  type="text"
                  placeholder={q.context ? "" : "Your answer…"}
                  onChange={checkMandatory}
                  className="w-full px-3 py-2 text-sm rounded border border-surface-border bg-surface-sunken text-ink outline-none focus:border-[var(--exl-midnight-70)] transition-colors"
                />
              )}
            </div>
          ))}
        </div>
      )}

      {/* KV block — shown when submitted + open */}
      {submitted && open && kvEntries.length > 0 && (
        <KVBlock entries={kvEntries} />
      )}

      {/* Footer — always pinned at bottom, hidden once submitted */}
      {!submitted && (
        <div
          className="px-4 py-2.5 flex items-center justify-between gap-2 shrink-0 border-t border-amber-200"
          style={{ background: "var(--surface-sunken)" }}
        >
          {/* F2: Skip disabled until mandatory filled */}
          <button
            type="button"
            onClick={() => handleSubmit(true)}
            disabled={!canSubmit}
            className={`text-[0.78rem] px-2 py-1 rounded transition-colors ${
              !canSubmit
                ? "text-ink-faint/40 cursor-not-allowed"
                : "text-ink-faint hover:text-ink-muted hover:bg-surface"
            }`}
          >
            Skip — use defaults
          </button>
          {/* F2: Submit disabled until mandatory filled */}
          <button
            type="button"
            onClick={() => handleSubmit(false)}
            disabled={!canSubmit}
            className={`inline-flex items-center gap-1.5 px-4 py-2 rounded text-[0.8rem] font-semibold text-white transition-colors ${
              !canSubmit ? "opacity-40 cursor-not-allowed" : "hover:bg-[var(--exl-orange)] active:scale-95"
            }`}
            style={{ background: "var(--exl-midnight)", letterSpacing: "var(--letter-spacing)" }}
          >
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
              <line x1="22" y1="2" x2="11" y2="13" />
              <polygon points="22 2 15 22 11 13 2 9 22 2" />
            </svg>
            Submit answers
          </button>
        </div>
      )}
    </div>
  );
}
