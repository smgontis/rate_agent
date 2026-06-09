"use client";

import { useState, useEffect, useRef } from "react";
import { useAgent, useCopilotChatConfiguration, CopilotKitProvider, useRenderTool } from "@copilotkit/react-core/v2";
import { z } from "zod";
import { InterruptBridgeProvider } from "@/contexts/InterruptBridgeContext";
import { SummaryCard, type SummaryCardData } from "@/components/SummaryCard";
import { ExtractionPlanCard, type ExtractionPlanData } from "@/components/ExtractionPlanCard";
import { RateTable, type RateTableData } from "@/components/RateTable";
import { AgentStepsPanel } from "@/components/AgentStepsPanel";
import { useRateSession } from "@/hooks/useRateSession";
import { useInterruptBridge } from "@/contexts/InterruptBridgeContext";

function PlanReuseCard({
  targetSheet,
  currentRateId,
  currentRateType,
  onApply,
  onCancel,
}: {
  targetSheet: string;
  currentRateId: string;
  currentRateType: string;
  onApply: (rateId: string, rateType: string) => void;
  onCancel: () => void;
}) {
  const [rateId, setRateId] = useState(currentRateId);
  const [rateType, setRateType] = useState(currentRateType);

  return (
    <div className="mx-4 my-2 rounded-lg border border-surface-border bg-white overflow-hidden max-w-lg animate-fade-up">
      <div className="flex items-center gap-2 px-4 py-3 border-b border-surface-border bg-surface-raised">
        <svg className="w-4 h-4 text-brand-500 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
        </svg>
        <h3 className="text-sm font-semibold text-ink">Apply plan to {targetSheet}?</h3>
      </div>
      <div className="px-4 py-3 flex flex-col gap-3">
        <p className="text-xs text-ink-muted">I&apos;ll use the same column mappings and schema. You can update Rate ID and Rate Type for this sheet.</p>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="text-[0.68rem] font-semibold text-ink-muted uppercase tracking-wide block mb-1">Rate ID *</label>
            <input
              type="text"
              value={rateId}
              onChange={(e) => setRateId(e.target.value)}
              className="w-full px-3 py-1.5 text-sm border border-surface-border rounded bg-white text-ink outline-none focus:border-brand-500"
              placeholder="e.g. B0805IB07B"
            />
          </div>
          <div>
            <label className="text-[0.68rem] font-semibold text-ink-muted uppercase tracking-wide block mb-1">Rate Type *</label>
            <input
              type="text"
              value={rateType}
              onChange={(e) => setRateType(e.target.value)}
              className="w-full px-3 py-1.5 text-sm border border-surface-border rounded bg-white text-ink outline-none focus:border-brand-500"
              placeholder="e.g. PR, DB, CV"
            />
          </div>
        </div>
      </div>
      <div className="flex items-center justify-between px-4 py-3 border-t border-surface-border bg-surface-sunken">
        <button
          type="button"
          onClick={onCancel}
          className="text-xs text-ink-faint px-3 py-1.5 rounded hover:bg-surface-border transition-colors"
        >
          Cancel
        </button>
        <button
          type="button"
          disabled={!rateId.trim() || !rateType.trim()}
          onClick={() => onApply(rateId.trim(), rateType.trim())}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded text-[0.8rem] font-semibold text-white transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
          style={{ background: "var(--exl-midnight)" }}
        >
          Apply &amp; Extract →
        </button>
      </div>
    </div>
  );
}


function RobotAvatar() {
  return (
    <div className="w-7 h-7 rounded-full flex items-center justify-center shrink-0 bg-white border border-surface-border overflow-hidden">
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 411 512.455" className="w-5 h-5">
        <path fill="#213853" fillRule="nonzero" d="M372.051 147.174c10.205 1 19.394 5.584 26.275 12.467 7.82 7.818 12.674 18.613 12.674 30.497v40.881c0 11.883-4.854 22.678-12.674 30.497-6.871 6.872-16.042 11.453-26.228 12.463-2.76 35.268-32.451 63.241-68.401 63.241H248.96v17.858c7.963 2.394 13.813 9.792 13.861 18.485h25.01c43.316 0 78.72 35.404 78.72 78.72v49.752c0 5.755-4.665 10.42-10.419 10.42H57.101c-5.754 0-10.419-4.665-10.419-10.42v-49.752c0-43.316 35.404-78.72 78.72-78.72h24.063c.048-8.668 5.917-16.076 13.861-18.479V337.22h-54.737c-35.914 0-65.579-27.915-68.391-63.133-10.704-.735-20.363-5.408-27.524-12.571C4.854 253.697 0 242.902 0 231.019v-40.881c0-11.884 4.854-22.679 12.674-30.497 7.171-7.173 16.847-11.85 27.571-12.574 3.063-34.97 32.609-62.609 68.344-62.609h87.316V61.51a31.659 31.659 0 01-11.948-7.508c-5.724-5.725-9.266-13.635-9.266-22.368 0-8.734 3.542-16.643 9.266-22.368C189.682 3.542 197.592 0 206.324 0c8.733 0 16.643 3.542 22.367 9.267 5.725 5.723 9.267 13.632 9.267 22.367 0 8.733-3.542 16.643-9.267 22.367a31.649 31.649 0 01-11.948 7.509v22.948h86.954c35.772 0 65.342 27.695 68.354 62.716z"/>
        <path fill="#495F7C" d="M238.541 337.22v17.044h-64.797V337.22z"/>
        <path fill="#DD786D" d="M39.977 263.614c-16.53-1.618-29.558-15.658-29.558-32.595v-40.881c0-16.937 13.028-30.977 29.558-32.595v106.071z"/>
        <path fill="#EE9983" d="M39.977 250.267c-16.53-1.618-29.558-15.659-29.558-32.596v-27.533c0-16.937 13.028-30.976 29.558-32.595v92.724z"/>
        <path fill="#DD786D" d="M372.309 263.462c15.914-2.202 28.272-15.948 28.272-32.443v-40.881c0-16.495-12.358-30.241-28.272-32.443v105.767z"/>
        <path fill="#EE9983" d="M372.309 250.115c15.914-2.202 28.272-15.948 28.272-32.444v-27.533c0-16.495-12.358-30.241-28.272-32.442v92.419z"/>
        <path fill="#DFDCDF" d="M108.589 94.937h195.108c31.974 0 58.133 26.159 58.133 58.132v115.54c0 31.973-26.159 58.132-58.133 58.132H108.589c-31.974 0-58.133-26.159-58.133-58.132v-115.54c0-31.973 26.159-58.132 58.133-58.132z"/>
        <path fill="#F9F2F5" d="M104.421 94.937h182.605c31.972 0 58.133 26.168 58.133 58.132v115.54c0 16.042-6.594 30.633-17.203 41.18a57.64 57.64 0 01-21.377 4.096H123.974c-31.965 0-58.133-26.16-58.133-58.132v-115.54c0-25.373 11.859-45.276 38.58-45.276z"/>
        <path fill="#F0AB9E" d="M206.325 10.419c11.716 0 21.214 9.498 21.214 21.215s-9.498 21.214-21.214 21.214c-11.717 0-21.215-9.497-21.215-21.214 0-11.717 9.498-21.215 21.215-21.215z"/>
        <path fill="#EA8D7A" d="M227.501 32.89c-.65 11.133-9.881 19.959-21.177 19.959-9.487 0-17.519-6.228-20.232-14.819.651-11.132 9.882-19.958 21.176-19.958 9.488 0 17.52 6.228 20.233 14.818z"/>
        <path fill="#FAF4F4" d="M168.871 364.682h74.543c4.908 0 8.929 3.986 8.988 8.881h-92.518c.058-4.895 4.08-8.881 8.987-8.881z"/>
        <path fill="#F2EBEC" d="M132.26 383.982h148.364c.225.416.526.8.901 1.132 4.08 3.602 7.715 7.879 10.912 12.302 3.222 4.459 6.025 9.122 8.403 13.424 4.133 7.479 6.384 13.587 7.591 19.801 1.22 6.285 1.412 12.9 1.412 21.225v49.998c0 .058.001.115.004.172h-206.81c.002-.057.004-.114.004-.172v-49.998c0-8.325.192-14.94 1.412-21.225 1.207-6.214 3.457-12.322 7.591-19.801 2.378-4.302 5.182-8.965 8.404-13.424 3.197-4.423 6.831-8.7 10.912-12.302a4.14 4.14 0 00.9-1.132zm160.087.154c35.481 2.346 63.785 32.099 63.785 68.147v20.154a4.002 4.002 0 00-.219-.006h-37.734v-20.565c0-8.754-.215-15.773-1.576-22.787-1.376-7.086-3.89-13.956-8.47-22.243-2.486-4.499-5.457-9.429-8.956-14.272-2.093-2.896-4.367-5.744-6.83-8.428zm63.785 96.626v21.274h-37.957c.002-.057.004-.114.004-.172v-21.097h37.734c.073 0 .146-.002.219-.005zM94.709 502.036H57.101v-21.273c.062.003.124.004.187.004h37.417v21.097c0 .058.002.115.004.172zm-.004-29.605H57.288c-.063 0-.125.002-.187.004v-20.152c0-35.923 28.106-65.596 63.414-68.123-2.454 2.676-4.72 5.517-6.807 8.404-3.499 4.842-6.47 9.772-8.957 14.272-4.58 8.288-7.094 15.157-8.47 22.243-1.362 7.014-1.576 14.033-1.576 22.787v20.565z"/>
        <path fill="#233551" fillRule="nonzero" d="M98.871 472.431a4.168 4.168 0 010 8.336H57.288a4.169 4.169 0 010-8.336h41.583zM162.039 408.205h89.154c12.956 0 23.565 10.618 23.565 23.565v24.569c0 12.977-10.587 23.565-23.565 23.565h-89.154c-12.96 0-23.565-10.617-23.565-23.565V431.77c0-12.982 10.583-23.565 23.565-23.565z"/>
        <path fill="#EE9A87" d="M162.039 418.624h89.154c7.231 0 13.146 5.918 13.146 13.146v24.569c0 7.228-5.918 13.146-13.146 13.146h-89.154c-7.228 0-13.146-5.915-13.146-13.146V431.77c0-7.231 5.915-13.146 13.146-13.146z"/>
        <path fill="#213853" fillRule="nonzero" d="M137.619 159.185c11.492 0 21.899 4.66 29.43 12.192 7.532 7.531 12.192 17.938 12.192 29.43 0 22.985-18.637 41.623-41.622 41.623-11.493 0-21.899-4.66-29.431-12.192s-12.192-17.939-12.192-29.431 4.66-21.899 12.192-29.43c7.532-7.532 17.938-12.192 29.431-12.192z"/>
        <path fill="#3A506D" d="M137.619 165.437c19.535 0 35.37 15.835 35.37 35.37 0 19.534-15.835 35.371-35.37 35.371-19.535 0-35.371-15.837-35.371-35.371 0-19.535 15.836-35.37 35.371-35.37z"/>
        <path fill="#213853" fillRule="nonzero" d="M137.619 170.483c8.372 0 15.953 3.395 21.442 8.882 5.487 5.487 8.882 13.07 8.882 21.442 0 8.373-3.395 15.954-8.882 21.443-5.489 5.487-13.07 8.882-21.442 8.882-8.374 0-15.955-3.395-21.442-8.883-5.488-5.487-8.883-13.07-8.883-21.442s3.395-15.954 8.882-21.442c5.489-5.487 13.07-8.882 21.443-8.882z"/>
        <path fill="#AFE3F1" d="M137.619 176.734c13.296 0 24.073 10.777 24.073 24.073 0 13.295-10.777 24.073-24.073 24.073-13.295 0-24.074-10.778-24.074-24.073 0-13.296 10.779-24.073 24.074-24.073z"/>
        <path fill="#213853" fillRule="nonzero" d="M275.443 159.185c22.986 0 41.623 18.637 41.623 41.622 0 11.492-4.66 21.899-12.192 29.431-7.531 7.532-17.938 12.192-29.431 12.192-11.492 0-21.899-4.66-29.431-12.192-7.531-7.532-12.191-17.939-12.191-29.431s4.66-21.899 12.191-29.43c7.532-7.532 17.939-12.192 29.431-12.192z"/>
        <path fill="#374B66" d="M275.443 165.437c19.535 0 35.371 15.835 35.371 35.37 0 19.534-15.836 35.371-35.371 35.371-19.535 0-35.371-15.837-35.371-35.371 0-19.535 15.836-35.37 35.371-35.37z"/>
        <path fill="#213853" fillRule="nonzero" d="M275.443 170.483c8.373 0 15.954 3.395 21.443 8.882 5.487 5.488 8.882 13.07 8.882 21.442s-3.395 15.955-8.883 21.442c-5.487 5.488-13.07 8.883-21.442 8.883-8.373 0-15.955-3.395-21.442-8.883-5.487-5.487-8.883-13.07-8.883-21.442s3.396-15.954 8.883-21.442c5.488-5.487 13.07-8.882 21.442-8.882z"/>
        <path fill="#AFE3F1" d="M275.443 176.734c13.295 0 24.073 10.777 24.073 24.073 0 13.295-10.778 24.073-24.073 24.073s-24.073-10.778-24.073-24.073c0-13.296 10.778-24.073 24.073-24.073z"/>
        <path fill="#213853" fillRule="nonzero" d="M237.741 265.105a6.252 6.252 0 110 12.503h-63.197a6.252 6.252 0 110-12.503h63.197zM191.366 111.116a9.653 9.653 0 016.842 2.835 9.649 9.649 0 012.835 6.843 9.652 9.652 0 01-2.835 6.843 9.648 9.648 0 01-6.842 2.835 9.65 9.65 0 01-6.844-2.835 9.657 9.657 0 01-2.835-6.843 9.653 9.653 0 012.835-6.843 9.657 9.657 0 016.844-2.835z"/>
        <path fill="#3A506D" d="M191.366 115.284a5.51 5.51 0 110 11.02 5.51 5.51 0 110-11.02z"/>
        <path fill="#213853" fillRule="nonzero" d="M221.017 111.116a9.642 9.642 0 016.828 2.835h.015a9.649 9.649 0 012.835 6.843 9.652 9.652 0 01-2.835 6.843l-.296.269a9.634 9.634 0 01-13.374-.269h-.016a9.653 9.653 0 01-2.836-6.843 9.65 9.65 0 012.836-6.843l.296-.269a9.63 9.63 0 016.547-2.566z"/>
        <path fill="#3A506D" d="M221.017 115.284a5.51 5.51 0 11-5.511 5.51 5.51 5.51 0 015.511-5.51z"/>
        <path fill="#fff" d="M131.395 180.117c5.614 0 10.164 4.55 10.164 10.163 0 5.615-4.55 10.164-10.164 10.164s-10.164-4.549-10.164-10.164c0-5.613 4.55-10.163 10.164-10.163zM275.757 180.117c5.614 0 10.163 4.55 10.163 10.163 0 5.615-4.549 10.164-10.163 10.164s-10.164-4.549-10.164-10.164c0-5.613 4.55-10.163 10.164-10.163z"/>
        <path fill="#213853" fillRule="nonzero" d="M172.22 434.377a9.649 9.649 0 016.843 2.835 9.648 9.648 0 012.835 6.842 9.653 9.653 0 01-2.835 6.844 9.653 9.653 0 01-6.843 2.835 9.653 9.653 0 01-6.843-2.835 9.657 9.657 0 01-2.835-6.844 9.653 9.653 0 012.835-6.842 9.652 9.652 0 016.843-2.835z"/>
        <path fill="#3A506D" d="M172.22 438.544a5.51 5.51 0 11.001 11.02 5.51 5.51 0 01-.001-11.02z"/>
        <path fill="#213853" fillRule="nonzero" d="M241.012 434.377a9.632 9.632 0 016.827 2.835h.016a9.65 9.65 0 012.836 6.842 9.654 9.654 0 01-2.836 6.844l-.296.269a9.633 9.633 0 01-6.547 2.566 9.642 9.642 0 01-6.828-2.835h-.015a9.653 9.653 0 01-2.835-6.844 9.648 9.648 0 012.835-6.842l.296-.269a9.628 9.628 0 016.547-2.566z"/>
        <path fill="#3A506D" d="M241.012 438.544a5.511 5.511 0 110 11.022 5.511 5.511 0 010-11.022z"/>
      </svg>
    </div>
  );
}

// Extract attachment filenames from a message.
// CopilotKit v2 may store attachments as content blocks OR as a top-level `attachments` array.
// After the backend processes the message it may strip file content blocks, so we check both.
function getAttachmentNames(msg: Record<string, unknown>): string[] {
  // Top-level attachments array (CopilotKit v2 Attachment objects)
  const attachments = (msg as { attachments?: unknown }).attachments;
  if (Array.isArray(attachments) && attachments.length > 0) {
    const names = (attachments as Array<{ name?: string; metadata?: { filename?: string } }>)
      .map((a) => a?.name ?? a?.metadata?.filename)
      .filter(Boolean) as string[];
    if (names.length > 0) return names;
  }
  // Content blocks (original approach)
  if (!Array.isArray(msg.content)) return [];
  return (msg.content as Array<{ type?: string; metadata?: { filename?: string }; name?: string }>)
    .filter((block) => block.type !== "text" && (block.metadata?.filename ?? block.name))
    .map((block) => (block.metadata?.filename ?? block.name)!);
}

// Per-thread anchor map: locks each card to the first assistant message where it appears in state.
// Prevents cards from jumping to a newer message as the conversation grows.
// The anchor is keyed by (threadId + msgCount) — when the agent resets (messages emptied on a
// new run or page reload) the old anchor is stale. We track the message-list length at the time
// each anchor was set and clear it if the list shrinks (session reset / new run).
const _cardAnchors = new Map<string, { summary?: string; plan?: string; table?: string; msgCount?: number }>();
function _threadAnchors(threadId?: string) {
  const key = threadId ?? "__no_thread__";
  if (!_cardAnchors.has(key)) _cardAnchors.set(key, {});
  return _cardAnchors.get(key)!;
}
function _resetAnchorsIfStale(threadId: string | undefined, currentMsgCount: number) {
  const key = threadId ?? "__no_thread__";
  const existing = _cardAnchors.get(key);
  if (existing && existing.msgCount !== undefined && currentMsgCount < existing.msgCount) {
    // Message list shrank → new session run or page reload — invalidate all anchors
    _cardAnchors.set(key, {});
  }
}

// Returns true when message content looks like raw LLM JSON output (BUG-026).
// We hide these transient messages to avoid exposing internal plan JSON to users.
function _isRawJsonContent(content: unknown): boolean {
  if (typeof content !== "string") return false;
  const trimmed = content.trimStart();
  return (trimmed.startsWith("{") || trimmed.startsWith("[")) && trimmed.includes("\"");
}

// BUG-04 FIX: Scroll-to-bottom sentinel.
// Rendered after every last-assistant-message slot update. scrollIntoView fires
// whenever running/rateTable/extractionPlan/agentSteps change so new cards and
// HITL interrupts are always brought into view automatically.
function ChatScrollAnchor({
  running,
  rateTable,
  extractionPlan,
  agentSteps,
}: {
  running: boolean;
  rateTable: unknown;
  extractionPlan: unknown;
  agentSteps: unknown[];
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (ref.current) {
      ref.current.scrollIntoView({ behavior: "smooth", block: "end" });
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [running, rateTable, extractionPlan, agentSteps.length]);
  return <div ref={ref} style={{ height: 1 }} aria-hidden />;
}

function MessageRenderer({
  message,
  position,
}: {
  message: { id?: string; role?: string; name?: string; content?: unknown; args?: unknown; attachments?: unknown };
  position: "before" | "after";
}) {
  const chatConfig = useCopilotChatConfiguration();
  const threadId = chatConfig?.threadId;
  const { agentSteps, running, rateTable, summaryCard, extractionPlan, downloadUrl } = useRateSession(threadId);
  const { getActive } = useInterruptBridge();
  const { agent } = useAgent({ agentId: "rate_extraction_agent", threadId });

  if (position === "before" && message.role === "user") {
    const attachmentChips = getAttachmentNames(message as Record<string, unknown>);
    if (attachmentChips.length === 0) return null;
    return (
      <div className="flex flex-wrap justify-end gap-1.5 px-4 pt-1">
        {attachmentChips.map((name, i) => (
          <div
            key={i}
            className="flex items-center gap-1.5 px-2 py-1 rounded bg-surface-sunken border border-surface-border text-xs text-ink-muted max-w-[200px]"
          >
            <svg className="w-3.5 h-3.5 shrink-0 text-brand-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13" />
            </svg>
            <span className="truncate">{name}</span>
          </div>
        ))}
      </div>
    );
  }

  if (position === "before" && message.role === "assistant") {
    const messages = agent?.messages ?? [];
    const assistantMsgs = messages.filter((m: { role?: string }) => m.role === "assistant");
    const msgCount = assistantMsgs.length;

    // BUG-V2-00/V2-04: reset stale anchors if the message list shrank (new run / page reload)
    _resetAnchorsIfStale(threadId, msgCount);

    const anchors = _threadAnchors(threadId);
    const msgId = message.id ?? "";

    // Lock each card to the first assistant message where its state became available.
    if (summaryCard && !anchors.summary) { anchors.summary = msgId; anchors.msgCount = msgCount; }
    if (extractionPlan && !anchors.plan) { anchors.plan = msgId; anchors.msgCount = msgCount; }
    if (rateTable && !anchors.table) { anchors.table = msgId; anchors.msgCount = msgCount; }

    const showSummary = summaryCard && anchors.summary === msgId;

    // BUG-026: suppress raw JSON content — hide the robot avatar on these transient messages
    const rawContent = typeof message.content === "string" ? message.content : "";
    if (_isRawJsonContent(rawContent)) return null;

    return (
      <>
        {/* Robot avatar — floats left beside the message bubble, zero-height so it doesn't push content */}
        <div className="relative h-0 overflow-visible">
          <div className="absolute top-2 left-4 z-10">
            <RobotAvatar />
          </div>
        </div>

        {/* BUG-V2-08: Summary card rendered BEFORE (above) the assistant bubble text.
            This ensures the parse result appears above the "I've received 1 file…" text. */}
        {showSummary && <SummaryCard data={summaryCard as SummaryCardData} />}
      </>
    );
  }

  if (position === "after" && message.role === "assistant") {
    const messages = agent?.messages ?? [];
    const lastAssistantMsg = [...messages].reverse().find((m: { role?: string }) => m.role === "assistant");
    const isLastAssistant = message.id === lastAssistantMsg?.id;

    // BUG-026: suppress the after-slot rendering entirely on raw JSON messages too
    const rawContent = typeof message.content === "string" ? message.content : "";
    if (_isRawJsonContent(rawContent)) return null;

    // Re-read anchors (set in before slot above)
    const anchors = _threadAnchors(threadId);
    const msgId = message.id ?? "";

    const showPlan = extractionPlan && anchors.plan === msgId;
    const showTable = rateTable && anchors.table === msgId;

    const activeInterrupt = getActive();
    const isTableActive = activeInterrupt?.action === "approveAndExport";
    const isReuseActive = activeInterrupt?.action === "applyPlanToSheet";

    return (
      <>
        {/* Agent steps — only on last assistant message while running,
            AND only after the session has started (not on the idle intro message) */}
        {isLastAssistant && running && agentSteps.length > 0 && (
          (() => {
            // Suppress steps on the intro message when it's the only assistant message.
            // Once the user has sent at least one message, the intro message is no longer last,
            // so steps will correctly appear on the next assistant response.
            const assistantMsgs = messages.filter((m: { role?: string }) => m.role === "assistant");
            const userMsgs = messages.filter((m: { role?: string }) => m.role === "user");
            // Only show if there's at least one user message (file upload counts as user msg)
            if (userMsgs.length === 0) return null;
            // Don't show if this is still the very first assistant msg with no response yet after user input
            if (assistantMsgs.length === 1 && userMsgs.length > 0) {
              // The last message in the full list is from user — agent hasn't replied yet
              const allMsgs = messages as Array<{ role?: string }>;
              const lastMsg = allMsgs[allMsgs.length - 1];
              if (lastMsg?.role === "user") return null;
            }
            return <AgentStepsPanel steps={agentSteps} running={running} className="mx-4 mt-2 mb-1" />;
          })()
        )}

        {/* Extraction plan card — locked to the message it first appeared on */}
        {showPlan && (
          <ExtractionPlanCard
            data={extractionPlan as ExtractionPlanData}
            isActive={isLastAssistant && activeInterrupt?.action === "confirmExtractionPlan"}
            onConfirm={() => activeInterrupt?.resolve({ action: "confirmed" })}
            onEditAnswers={(corrections) => activeInterrupt?.resolve({ action: "corrections", text: corrections })}
          />
        )}

        {/* Rate table — locked to the message it first appeared on */}
        {showTable && (
          <RateTable
            data={rateTable as RateTableData}
            isActive={isTableActive}
            onApprove={() => activeInterrupt?.resolve({ action: "approved" })}
            onReject={(feedback) => activeInterrupt?.resolve({ action: "rejected", feedback })}
            downloadUrl={downloadUrl}
          />
        )}

        {/* Plan reuse card */}
        {isLastAssistant && isReuseActive && (
          <PlanReuseCard
            targetSheet={(activeInterrupt?.args as { target_sheet?: string } | undefined)?.target_sheet ?? ""}
            currentRateId={(activeInterrupt?.args as { current_rate_id?: string } | undefined)?.current_rate_id ?? ""}
            currentRateType={(activeInterrupt?.args as { current_rate_type?: string } | undefined)?.current_rate_type ?? ""}
            onApply={(rateId, rateType) => activeInterrupt?.resolve({ rate_id: rateId, rate_type: rateType })}
            onCancel={() => activeInterrupt?.resolve({ action: "cancelled" })}
          />
        )}

        {/* BUG-04 FIX: scroll anchor — brings new cards/messages into view */}
        {isLastAssistant && (
          <ChatScrollAnchor
            running={running}
            rateTable={rateTable}
            extractionPlan={extractionPlan}
            agentSteps={agentSteps}
          />
        )}
      </>
    );
  }

  return null;
}

const RENDERERS = [{ render: MessageRenderer }];

const extractRatesSchema = z.object({
  status: z.string().optional(),
  total_rows: z.number().optional(),
  tables: z.number().optional(),
  flagged_count: z.number().optional(),
});

function AgentToolRenderer() {
  useRenderTool(
    {
      name: "extractRates",
      parameters: extractRatesSchema,
      agentId: "rate_extraction_agent",
      render: (props) => {
        const p = props.parameters ?? {};
        const executing = props.status !== "complete";
        return (
          <div className="mx-4 my-1 flex items-center gap-3 px-3 py-2 rounded-lg border border-surface-border bg-surface-raised text-xs text-ink-muted">
            <svg
              className={`w-3.5 h-3.5 shrink-0 ${executing ? "text-brand-500 animate-spin" : "text-success"}`}
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={2}
            >
              {executing ? (
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                />
              ) : (
                <polyline points="20 6 9 17 4 12" />
              )}
            </svg>
            <span className="font-medium">
              {executing
                ? "Extracting…"
                : `Extracted ${p.total_rows ?? 0} rows · ${p.tables ?? 1} table${(p.tables ?? 1) !== 1 ? "s" : ""}`}
            </span>
            {!executing && (p.flagged_count ?? 0) > 0 && (
              <span className="badge bg-warning/10 border-warning/30 text-warning text-[0.65rem]">
                {p.flagged_count} flagged
              </span>
            )}
            {!executing && (
              <span className="badge bg-success/10 border-success/30 text-success text-[0.65rem]">
                Complete
              </span>
            )}
          </div>
        );
      },
    },
    [],
  );
  return null;
}

export default function SessionLayout({ children }: { children: React.ReactNode }) {
  return (
    <InterruptBridgeProvider>
      <CopilotKitProvider runtimeUrl="/api/copilotkit" renderCustomMessages={RENDERERS}>
        <AgentToolRenderer />
        {children}
      </CopilotKitProvider>
    </InterruptBridgeProvider>
  );
}
