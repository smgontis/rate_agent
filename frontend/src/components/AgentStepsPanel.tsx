"use client";

import { useState, useEffect } from "react";
import type { AgentStep } from "@/hooks/useRateSession";

interface Props {
  steps: AgentStep[];
  running: boolean;
  className?: string;
}

export function AgentStepsPanel({ steps, running, className = "" }: Props) {
  const [collapsed, setCollapsed] = useState(false);

  // Auto-expand when a new run starts
  useEffect(() => {
    if (running) setCollapsed(false);
  }, [running]);

  if (steps.length === 0) return null;

  const hasRunning = steps.some((s) => s.status === "running");

  return (
    <div className={`text-sm ${className}`}>
      {/* Header row */}
      <button
        className="w-full flex items-center justify-between py-1.5 text-left hover:opacity-80 transition-opacity"
        onClick={() => setCollapsed((c) => !c)}
      >
        <div className="flex items-center gap-2">
          {hasRunning ? (
            <span className="w-2 h-2 rounded-full bg-brand-500 animate-pulse shrink-0" />
          ) : (
            <span className="w-2 h-2 rounded-full bg-success shrink-0" />
          )}
          <span className="text-ink-muted font-medium">
            {hasRunning ? "Agent is working…" : `${steps.length} step${steps.length !== 1 ? "s" : ""} completed`}
          </span>
        </div>
        <span className="text-ink-faint text-xs">
          {collapsed ? "Show steps" : "Hide steps"}
        </span>
      </button>

      {/* Step list with vertical bar connector */}
      {!collapsed && (
        <ul className="border-l-2 border-surface-border ml-0.5 pl-3 py-1 flex flex-col gap-1.5">
          {steps.map((step, i) => (
            <li key={i} className="flex items-center gap-2 min-h-[20px]">
              <StepIcon status={step.status} />
              <span className={
                step.status === "running"
                  ? "shimmer-text"
                  : step.status === "done"
                  ? "text-ink-muted"
                  : "text-ink"
              }>
                {step.label}
              </span>
              {step.detail && (
                <span className="text-ink-faint font-mono text-xs truncate max-w-[180px]">
                  · {step.detail}
                </span>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function StepIcon({ status }: { status: AgentStep["status"] }) {
  if (status === "running") {
    return <span className="w-2 h-2 rounded-full bg-brand-500 animate-pulse shrink-0" />;
  }
  if (status === "error") {
    return (
      <svg className="w-3.5 h-3.5 text-danger shrink-0" viewBox="0 0 14 14" fill="none">
        <circle cx="7" cy="7" r="6" stroke="currentColor" strokeWidth="1.5" />
        <path d="M5 5l4 4M9 5l-4 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
      </svg>
    );
  }
  // done
  return (
    <svg className="w-3.5 h-3.5 text-success shrink-0" viewBox="0 0 14 14" fill="none">
      <circle cx="7" cy="7" r="6" stroke="currentColor" strokeWidth="1.5" />
      <path d="M4.5 7l2 2 3-3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
