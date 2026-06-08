"use client";

import { useEffect, useRef, useState } from "react";
import { useAgent } from "@copilotkit/react-core/v2";
import { getSession, updateSession, type SessionPhase } from "@/lib/sessions";

interface ExtractionPlanData {
  tables: Array<{
    table_id: string | number;
    rate_type: string;
    format_name?: string;
    column_assignments?: Record<string | number, string>;
    needs_clarification?: boolean;
  }>;
  summary_card?: Record<string, unknown>;
}

export interface AgentStep {
  label: string;
  detail?: string;
  status: "running" | "done" | "error";
}

interface SummaryCardData {
  doc_name: string;
  page_count: number;
  table_count: number;
  sheet_names?: string[];
  table_summaries?: Array<{ table_index: number; page: number; rows: number; columns: number; headers: string[] }>;
  rate_types: string[];
}

interface RateTableData {
  rows: Array<Record<string, unknown>>;
  columns: string[];
  flagged_count: number;
  total_rows: number;
}

interface AgentState {
  phase: string;
  error: string | null;
  download_url: string | null;
  progress_message: string | null;
  validation_result: { total_rows: number; flagged_count: number; } | null;
  cir_document: unknown;
  sidecar: Record<string, unknown>;
  render_summary_card: SummaryCardData | null;
  render_extraction_plan: ExtractionPlanData | null;
  render_rate_table: RateTableData | null;
  agent_steps: AgentStep[] | null;
  model_id: string | null;
}

export function useRateSession(threadId?: string) {
  const { agent } = useAgent({ agentId: "rate_extraction_agent", threadId });
  const state = agent?.state as AgentState | undefined;
  const running = agent?.isRunning ?? false;
  const activeThreadId = agent?.threadId ?? threadId;

  const phase = state?.phase ?? "idle";

  // Sticky refs: partial state emits overwrite earlier snapshots.
  // Once card data arrives, hold it until the session resets.
  const summaryRef = useRef<SummaryCardData | null>(null);
  const planRef = useRef<ExtractionPlanData | null>(null);
  const tableRef = useRef<RateTableData | null>(null);
  const checkpointLoadedRef = useRef<string | null>(null);
  const [, setCheckpointTick] = useState(0);

  if (state?.render_summary_card) summaryRef.current = state.render_summary_card;
  if (state?.render_extraction_plan) planRef.current = state.render_extraction_plan;
  if (state?.render_rate_table) tableRef.current = state.render_rate_table;

  // On mount (or threadId change): fetch persisted checkpoint state to restore cards
  // when the user refreshes or navigates back to a completed session.
  useEffect(() => {
    if (!threadId || checkpointLoadedRef.current === threadId) return;
    checkpointLoadedRef.current = threadId;

    fetch(`/api/state/${threadId}`)
      .then((r) => r.json())
      .then((data) => {
        let changed = false;
        if (data.render_summary_card && !summaryRef.current) { summaryRef.current = data.render_summary_card; changed = true; }
        if (data.render_extraction_plan && !planRef.current) { planRef.current = data.render_extraction_plan; changed = true; }
        if (data.render_rate_table && !tableRef.current) { tableRef.current = data.render_rate_table; changed = true; }
        if (changed) setCheckpointTick((n) => n + 1);
      })
      .catch(() => { /* checkpoint unavailable — no-op */ });
  }, [threadId]);

  // Writeback: keep localStorage in sync so dashboard badges stay current
  useEffect(() => {
    if (!activeThreadId || !phase || phase === "idle") return;
    updateSession(activeThreadId, { phase: phase as SessionPhase });
  }, [phase, activeThreadId]);

  const fileNames = (activeThreadId ? getSession(activeThreadId)?.fileNames : undefined) ?? [];

  return {
    phase,
    running: running ?? false,
    error: state?.error ?? null,
    downloadUrl: state?.download_url ?? null,
    progressMessage: state?.progress_message ?? null,
    validationResult: state?.validation_result ?? null,
    cirDocument: state?.cir_document ?? null,
    sidecar: state?.sidecar ?? {},
    summaryCard: summaryRef.current,
    extractionPlan: planRef.current,
    rateTable: tableRef.current,
    agentSteps: state?.agent_steps ?? [],
    fileNames,
    threadId: activeThreadId,
    modelId: state?.model_id ?? null,
  };
}
