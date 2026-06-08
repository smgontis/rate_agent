"use client";

import * as React from "react";

// ── PromptInput (container) ──────────────────────────────────────────────────

interface PromptInputProps {
  value?: string;
  onValueChange?: (value: string) => void;
  isLoading?: boolean;
  onSubmit?: () => void;
  className?: string;
  children: React.ReactNode;
}

const PromptInputContext = React.createContext<{
  value: string;
  onValueChange: (v: string) => void;
  isLoading: boolean;
  onSubmit: () => void;
}>({ value: "", onValueChange: () => {}, isLoading: false, onSubmit: () => {} });

export function PromptInput({
  value = "",
  onValueChange = () => {},
  isLoading = false,
  onSubmit = () => {},
  className = "",
  children,
}: PromptInputProps) {
  return (
    <PromptInputContext.Provider value={{ value, onValueChange, isLoading, onSubmit }}>
      <div
        className={`rounded-2xl border border-surface-border bg-surface px-3 py-2 shadow-sm ${className}`}
      >
        {children}
      </div>
    </PromptInputContext.Provider>
  );
}

// ── PromptInputTextarea ──────────────────────────────────────────────────────

interface PromptInputTextareaProps {
  placeholder?: string;
  className?: string;
}

export function PromptInputTextarea({ placeholder, className = "" }: PromptInputTextareaProps) {
  const { value, onValueChange, onSubmit } = React.useContext(PromptInputContext);

  return (
    <textarea
      value={value}
      onChange={(e) => onValueChange(e.target.value)}
      onKeyDown={(e) => {
        if (e.key === "Enter" && !e.shiftKey) {
          e.preventDefault();
          onSubmit();
        }
      }}
      placeholder={placeholder}
      rows={1}
      className={`w-full resize-none bg-transparent text-sm text-ink placeholder:text-ink-faint outline-none py-1 max-h-32 overflow-y-auto ${className}`}
      style={{ fieldSizing: "content" } as React.CSSProperties}
    />
  );
}

// ── PromptInputActions (bottom action bar) ───────────────────────────────────

interface PromptInputActionsProps {
  children: React.ReactNode;
  className?: string;
}

export function PromptInputActions({ children, className = "" }: PromptInputActionsProps) {
  return <div className={`flex items-center gap-2 ${className}`}>{children}</div>;
}

// ── PromptInputAction (wraps a single action button with tooltip) ────────────

interface PromptInputActionProps {
  tooltip?: string;
  children: React.ReactNode;
}

export function PromptInputAction({ tooltip, children }: PromptInputActionProps) {
  return (
    <div title={tooltip} className="relative flex items-center">
      {children}
    </div>
  );
}
