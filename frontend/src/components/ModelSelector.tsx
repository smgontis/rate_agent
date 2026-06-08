"use client";

import React, { useState, useRef, useEffect } from "react";

export const MODEL_OPTIONS = [
  {
    id: "anthropic.claude-haiku-4-5-20251001",
    label: "Claude Haiku 4.5",
    description: "Fast · Default",
  },
  {
    id: "us.anthropic.claude-sonnet-4-20250514-v1:0",
    label: "Claude Sonnet 4",
    description: "More capable · Slower",
  },
] as const;

export type ModelId = typeof MODEL_OPTIONS[number]["id"];

export const DEFAULT_MODEL_ID: ModelId = "anthropic.claude-haiku-4-5-20251001";

interface ModelSelectorProps {
  value: ModelId;
  onChange: (modelId: ModelId) => void;
  disabled?: boolean;
  /** Render as a compact icon+label chip, no outer border (use inside input pill) */
  inline?: boolean;
}

export function ModelSelector({ value, onChange, disabled, inline = false }: ModelSelectorProps) {
  const [open, setOpen] = useState(false);
  const [dropdownStyle, setDropdownStyle] = useState<React.CSSProperties>({});
  const buttonRef = useRef<HTMLButtonElement>(null);
  const current = MODEL_OPTIONS.find((m) => m.id === value) ?? MODEL_OPTIONS[0];

  // Position the dropdown using fixed coordinates so it escapes any overflow:hidden ancestor
  useEffect(() => {
    if (!open || !buttonRef.current) return;
    const rect = buttonRef.current.getBoundingClientRect();
    const dropdownHeight = MODEL_OPTIONS.length * 56 + 8; // estimate: ~56px per option + padding
    const spaceAbove = rect.top;
    const spaceBelow = window.innerHeight - rect.bottom;
    const placeAbove = spaceBelow < dropdownHeight && spaceAbove > spaceBelow;

    setDropdownStyle({
      position: "fixed",
      left: rect.left,
      width: Math.max(rect.width, 200),
      zIndex: 9999,
      ...(placeAbove
        ? { bottom: window.innerHeight - rect.top + 4 }
        : { top: rect.bottom + 4 }),
    });
  }, [open]);

  return (
    <div className="relative">
      <button
        ref={buttonRef}
        type="button"
        disabled={disabled}
        onClick={() => setOpen((o) => !o)}
        className={
          inline
            ? "flex items-center gap-1 px-2 py-1 rounded-full text-[0.7rem] font-medium transition-colors bg-transparent hover:bg-black/5 disabled:opacity-40 disabled:cursor-not-allowed text-[#666]"
            : "flex items-center gap-1.5 px-2 py-1 rounded text-[0.72rem] font-medium transition-colors border border-surface-border bg-surface hover:bg-surface-sunken disabled:opacity-40 disabled:cursor-not-allowed"
        }
        style={inline ? {} : { color: "var(--ink-muted)", minWidth: "130px" }}
        aria-label="Select model"
      >
        <svg className="w-3 h-3 shrink-0 text-brand-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <circle cx="12" cy="12" r="3" />
          <path d="M12 1v4M12 19v4M4.22 4.22l2.83 2.83M16.95 16.95l2.83 2.83M1 12h4M19 12h4M4.22 19.78l2.83-2.83M16.95 7.05l2.83-2.83" />
        </svg>
        <span className={`text-left truncate ${inline ? "" : "flex-1"}`}>
          {inline ? current.label.replace("Claude ", "") : current.label}
        </span>
        <svg
          className="w-3 h-3 shrink-0 transition-transform"
          style={{ transform: open ? "rotate(180deg)" : "rotate(0deg)" }}
          fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}
        >
          <polyline points="6 9 12 15 18 9" />
        </svg>
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-[9998]" onClick={() => setOpen(false)} />
          <div
            className="rounded-lg border border-surface-border bg-white shadow-xl py-1"
            style={dropdownStyle}
          >
            {MODEL_OPTIONS.map((model) => (
              <button
                key={model.id}
                type="button"
                onClick={() => { onChange(model.id); setOpen(false); }}
                className="w-full flex items-start gap-2.5 px-3 py-2.5 hover:bg-surface-sunken transition-colors text-left"
              >
                <div
                  className="w-4 h-4 rounded-full border-2 mt-0.5 shrink-0 flex items-center justify-center"
                  style={{
                    borderColor: value === model.id ? "var(--color-brand-500)" : "var(--color-surface-border)",
                    background: value === model.id ? "var(--color-brand-500)" : "transparent",
                  }}
                >
                  {value === model.id && (
                    <div className="w-1.5 h-1.5 rounded-full bg-white" />
                  )}
                </div>
                <div>
                  <p className="text-[0.8rem] font-medium text-ink leading-snug">{model.label}</p>
                  <p className="text-[0.7rem] text-ink-faint mt-0.5">{model.description}</p>
                </div>
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
