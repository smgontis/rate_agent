"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { CopilotChat, CopilotChatConfigurationProvider, useAgentContext } from "@copilotkit/react-core/v2";
import { useAgent } from "@copilotkit/react-core/v2";
import { DEFAULT_MODEL_ID, MODEL_OPTIONS, type ModelId } from "@/components/ModelSelector";
import { getUser, signOut } from "@/lib/auth";
import { EXL_MIDNIGHT, EXL_ORANGE, EXL_LIGHT_BLUE, EXL_LETTER_SPACING } from "@/lib/exl-brand";
import { getSessions, getSession, deleteSession, createSession, updateSession, type RateSession, type SessionPhase } from "@/lib/sessions";
import { SourcePreview, SourcePreviewView, type SourcePreviewData } from "@/components/SourcePreview";
import { useRateSession } from "@/hooks/useRateSession";
import { useAgentActions } from "@/hooks/useAgentActions";
import { useStallDetector } from "@/hooks/useStallDetector";
import { makeInterruptAwareInput, type InputPropsRef } from "@/components/InterruptAwareInput";

const PHASE_DOT: Record<SessionPhase, string> = {
  idle:            "bg-ink-faint",
  uploading:       "bg-brand-500 animate-pulse",
  processing:      "bg-brand-500 animate-pulse",
  ready:           "bg-success",
  parsing:         "bg-brand-500 animate-pulse",
  plan_generating: "bg-brand-500 animate-pulse",
  plan_ready:      "bg-warning",
  extracting:      "bg-brand-500 animate-pulse",
  review_ready:    "bg-warning animate-pulse",
  approved:        "bg-success",
  exporting:       "bg-brand-500 animate-pulse",
  exported:        "bg-success",
  error:           "bg-danger",
};

const PHASE_LABEL: Record<SessionPhase, string> = {
  idle:            "Idle",
  uploading:       "Uploading",
  processing:      "Processing",
  ready:           "Ready",
  parsing:         "Parsing…",
  plan_generating: "Generating plan…",
  plan_ready:      "Plan ready",
  extracting:      "Extracting…",
  review_ready:    "Awaiting review",
  approved:        "Approved",
  exporting:       "Exporting…",
  exported:        "Exported",
  error:           "Error",
};

const ACTIVE_PHASES: SessionPhase[] = ["uploading","processing","parsing","extracting"];
const TERMINAL_PHASES: SessionPhase[] = ["exported","error"];

// Ordered workflow steps for the timeline
const TIMELINE_STEPS: { id: SessionPhase; label: string }[] = [
  { id: "parsing",      label: "Parse" },
  { id: "plan_ready",   label: "Plan" },
  { id: "extracting",   label: "Extract" },
  { id: "review_ready", label: "Review" },
  { id: "exported",     label: "Export" },
];

const TIMELINE_ORDER: SessionPhase[] = TIMELINE_STEPS.map((s) => s.id);

const EARLY_PHASES: SessionPhase[] = ["idle", "uploading", "processing", "ready"];

// Maps phases that fall between timeline steps to the nearest step index so dots
// don't reset to grey during intermediate phases (fixes BUG-V2-06).
const PHASE_TO_TIMELINE_IDX: Partial<Record<SessionPhase, number>> = {
  plan_generating: TIMELINE_ORDER.indexOf("plan_ready"),   // Plan dot active while generating
  exporting:       TIMELINE_ORDER.indexOf("exported"),     // Export dot active while exporting
};

function PhaseTimeline({ phase }: { phase: SessionPhase }) {
  const currentIdx = TIMELINE_ORDER.indexOf(phase);
  // Map early phases to -1 (nothing done yet); map intermediate phases to their
  // nearest timeline step so dots don't flicker back to grey.
  const effectiveIdx = EARLY_PHASES.includes(phase)
    ? -1
    : currentIdx !== -1
      ? currentIdx
      : (PHASE_TO_TIMELINE_IDX[phase] ?? -1);
  const isEarlyActive = ["uploading", "processing"].includes(phase);

  return (
    <div className="flex items-center gap-0">
      {TIMELINE_STEPS.map((step, i) => {
        const stepIdx = TIMELINE_ORDER.indexOf(step.id);
        const done    = stepIdx < effectiveIdx || (phase === "exported" && step.id === "exported");
        const active  = !EARLY_PHASES.includes(phase) && (
          step.id === phase ||
          (phase === "approved" && step.id === "review_ready") ||
          (phase === "plan_generating" && step.id === "plan_ready") ||
          (phase === "exporting" && step.id === "exported")
        );
        // First step pulses during early active phases to show work is happening
        const earlyPulse = isEarlyActive && i === 0;
        return (
          <div key={step.id} className="flex items-center">
            <div className="flex flex-col items-center gap-0.5">
              <div className={`w-2 h-2 rounded-full ${
                done      ? "bg-success" :
                active    ? `bg-brand-500${ACTIVE_PHASES.includes(phase) ? " animate-pulse" : ""}` :
                earlyPulse ? "bg-brand-500 animate-pulse" :
                              "bg-surface-border"
              }`} />
              <span className={`text-[11px] font-medium leading-none ${
                done ? "text-success" : (active || earlyPulse) ? "text-white" : "text-white/40"
              }`}>{step.label}</span>
            </div>
            {i < TIMELINE_STEPS.length - 1 && (
              <div className={`w-8 h-px mb-3 mx-1 ${done ? "bg-success" : "bg-surface-border"}`} />
            )}
          </div>
        );
      })}
    </div>
  );
}

function fmt(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric" });
}


function AgentActionsProvider() {
  useAgentActions();
  return null;
}

function ChatEmptyOverlay({ sessionId }: { sessionId: string }) {
  const { agent } = useAgent({ agentId: "rate_extraction_agent", threadId: sessionId });
  const hasMessages = (agent?.messages ?? []).filter((m: { role?: string }) => m.role !== "system").length > 0;
  if (hasMessages) return null;
  return (
    <div className="absolute inset-0 flex flex-col items-center justify-center gap-4 px-6 text-center pointer-events-none select-none z-10">
      <div className="w-12 h-12 rounded-2xl bg-brand-50 flex items-center justify-center">
        <svg className="w-6 h-6 text-brand-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h3.75M9 15h3.75M9 18h3.75m3 .75H18a2.25 2.25 0 002.25-2.25V6.108c0-1.135-.845-2.098-1.976-2.192a48.424 48.424 0 00-1.123-.08m-5.801 0c-.065.21-.1.433-.1.664 0 .414.336.75.75.75h4.5a.75.75 0 00.75-.75 2.25 2.25 0 00-.1-.664m-5.8 0A2.251 2.251 0 0113.5 2.25H15c1.012 0 1.867.668 2.15 1.586m-5.8 0c-.376.023-.75.05-1.124.08C9.095 4.01 8.25 4.973 8.25 6.108V8.25m0 0H4.875c-.621 0-1.125.504-1.125 1.125v11.25c0 .621.504 1.125 1.125 1.125h9.75c.621 0 1.125-.504 1.125-1.125V9.375c0-.621-.504-1.125-1.125-1.125H8.25zM6.75 12h.008v.008H6.75V12zm0 3h.008v.008H6.75V15zm0 3h.008v.008H6.75V18z" />
        </svg>
      </div>
      <div>
        <p className="text-sm font-medium text-ink">Upload a rate card to get started</p>
        <p className="text-xs text-ink-faint mt-1">Click <strong>+</strong> to attach a PDF or Excel file, or type a question below</p>
      </div>
    </div>
  );
}

function ChatPanel({ session, onPhaseChange, onSessionRename }: { session: RateSession; onPhaseChange: (p: SessionPhase) => void; onSessionRename?: (name: string) => void }) {
  const { phase, running, error: agentError, downloadUrl, sidecar, progressMessage, modelId: persistedModelId } = useRateSession(session.id);
  const [selectedModel, setSelectedModel] = useState<ModelId>(() => {
    // Validate against known options — old sessions may have a stale/bad model ID
    const valid = MODEL_OPTIONS.map((m) => m.id as string);
    return (persistedModelId && valid.includes(persistedModelId))
      ? (persistedModelId as ModelId)
      : DEFAULT_MODEL_ID;
  });

  useAgentContext({
    description: "The Bedrock model ID to use for all LLM calls in this session",
    value: { model_id: selectedModel },
  });

  useEffect(() => {
    if (phase !== "idle") onPhaseChange(phase as SessionPhase);
  }, [phase, onPhaseChange]);
  const { stalled } = useStallDetector(phase, running);

  // Boot-time phase from localStorage
  const localPhase = (getSession(session.id)?.phase ?? "idle") as SessionPhase;
  const effectivePhase = (phase !== "idle" ? phase : localPhase) as SessionPhase;

  // Stable component reference for the CopilotChat input slot.
  // BUG-02 FIX: factory depends ONLY on hasDocuments so the component identity
  // never changes when running/effectivePhase/selectedModel update — those values
  // are forwarded via a ref so the inner component always reads the latest value
  // without causing a remount.
  const hasDocuments = !!session.fileNames?.length;
  const inputPropsRef = useRef<InputPropsRef>({ running, effectivePhase, selectedModel, setSelectedModel });
  useEffect(() => {
    inputPropsRef.current = { running, effectivePhase, selectedModel, setSelectedModel };
  });
  const inputComponent = useMemo(
    () => makeInterruptAwareInput(hasDocuments, inputPropsRef),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [hasDocuments],
  );
  const [previewData, setPreviewData] = useState<SourcePreviewData | null>(null);
  const [showPreview, setShowPreview] = useState(false);

  useEffect(() => {
    const handler = (e: Event) => {
      const { provenanceId } = (e as CustomEvent<{ provenanceId: string }>).detail;
      if (!provenanceId) return;
      const record = (sidecar as Record<string, unknown>)[provenanceId];
      setPreviewData(record ? (record as SourcePreviewData) : { provenance_id: provenanceId });
      setShowPreview(true);
    };
    window.addEventListener("requestSourcePreview", handler);
    return () => window.removeEventListener("requestSourcePreview", handler);
  }, [sidecar]);

  useEffect(() => {
    if (!showPreview) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setShowPreview(false); };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [showPreview]);

  const isError = effectivePhase === "error";


  // S3 upload handler wired into CopilotKit's native "+" attachment button
  const handleAttachmentUpload = useCallback(async (file: File) => {
    const urlRes = await fetch("/api/upload-url", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: file.name, contentType: file.type, threadId: session.id }),
    });
    if (!urlRes.ok) {
      const { error } = await urlRes.json();
      throw new Error(error || "Failed to get upload URL");
    }
    const { presignedPutUrl, s3Key } = await urlRes.json();

    const putRes = await fetch(presignedPutUrl, {
      method: "PUT",
      headers: { "Content-Type": file.type },
      body: file,
    });
    if (!putRes.ok) {
      let detail = "";
      try {
        const xml = await putRes.text();
        const match = xml.match(/<Code>(.+?)<\/Code>/);
        if (match) detail = `: ${match[1]}`;
      } catch { /* CORS may block reading the error body */ }
      throw new Error(`S3 upload failed (${putRes.status})${detail}`);
    }

    const completeRes = await fetch("/api/upload-complete", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ s3Keys: [s3Key], threadId: session.id }),
    });
    if (!completeRes.ok) {
      const { error } = await completeRes.json();
      throw new Error(error || "Upload notification failed");
    }

    // Persist filename so attachment chips survive page reload
    const existing = getSession(session.id);
    const updatedFileNames = [...(existing?.fileNames ?? []), file.name];
    updateSession(session.id, {
      s3Keys: [...(existing?.s3Keys ?? []), s3Key],
      fileNames: updatedFileNames,
    });

    // Auto-rename from filename if still using the generic default name (first upload only)
    const isDefaultName = /^Session [A-Z][a-z]+ \d+$/.test(existing?.name ?? "");
    if (isDefaultName && file.name && updatedFileNames.length === 1) {
      const derivedName = file.name.replace(/\.[^.]+$/, ""); // strip extension
      updateSession(session.id, { name: derivedName });
      onSessionRename?.(derivedName);
    }

    return { type: "url" as const, value: s3Key, mimeType: file.type };
  }, [session.id]);

  return (
    <div className="flex-1 flex flex-col min-h-0 overflow-hidden">
      {/* Sticky approval banner — visible when rate table is large and Approve card is far below */}
      {effectivePhase === "review_ready" && (
        <div className="px-4 py-2 border-b border-warning/30 bg-warning/5 flex items-center justify-between shrink-0">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-warning animate-pulse shrink-0" />
            <span className="text-sm font-medium text-warning">Awaiting your approval</span>
          </div>
          <button
            className="text-xs px-3 py-1.5 rounded-lg border border-warning/40 text-warning hover:bg-warning/10 transition-colors font-medium"
            onClick={() => {
              const chatEl = document.querySelector('[data-copilot-chat]') ??
                             document.querySelector('.copilotkit-chat-window') ??
                             document.querySelector('[class*="copilotkit"]');
              if (chatEl) {
                chatEl.scrollTop = chatEl.scrollHeight;
              } else {
                window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });
              }
            }}
          >
            ↓ Jump to Approve
          </button>
        </div>
      )}

      <SourcePreview />

      {/* Error banner */}
      {isError && (
        <div className="px-4 py-3 bg-danger/10 border-b border-danger/30 text-sm text-danger shrink-0">
          {`Agent error: ${agentError ?? "Upload failed — please create a new session with a valid file."}`}
        </div>
      )}

      {/* Source preview panel */}
      {showPreview && (
        <div
          className="px-4 py-2 border-b border-surface-border bg-white shrink-0"
          onClick={(e) => { if (e.target === e.currentTarget) setShowPreview(false); }}
        >
          <div className="relative animate-fade-up">
            <button
              onClick={() => setShowPreview(false)}
              className="absolute top-2 right-2 btn-ghost p-1.5 z-10"
              aria-label="Close source preview"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
            {previewData ? (
              <SourcePreviewView data={previewData} />
            ) : (
              <p className="text-sm text-ink-muted italic p-4">Source reference unavailable for this cell.</p>
            )}
          </div>
        </div>
      )}

      {/* CopilotKit chat — flex-1 takes remaining space */}
      {/* The extra flex-col wrapper ensures CopilotChatConfigurationProvider (which renders a
          plain unstyled div) gets a bounded height so [data-copilotkit] > BoundScrollView
          has clientHeight > 0 and auto-scroll fires correctly. */}
      <div className="flex-1 min-h-0 relative flex flex-col">
        <div className="flex-1 min-h-0 flex flex-col">
        <CopilotChatConfigurationProvider agentId="rate_extraction_agent" threadId={session.id}>
          <AgentActionsProvider />
          <ChatEmptyOverlay sessionId={session.id} />
          <CopilotChat
            agentId="rate_extraction_agent"
            threadId={session.id}
            className="flex-1 min-h-0"
            labels={{
              modalHeaderTitle: session.name,
              chatDisclaimerText: "",
            }}
            attachments={{
              enabled: true,
              accept: ".pdf,.xlsx,.xls",
              onUpload: handleAttachmentUpload,
              onUploadFailed: ({ message }) => console.error("Attachment upload failed:", message),
            }}
            input={inputComponent}
          />
        </CopilotChatConfigurationProvider>
        </div>
      </div>

      {/* Status indicators — pinned below chat, above input area */}
      {stalled && (
        <div
          role="status"
          aria-live="polite"
          className="px-4 py-2 border-t border-surface-border bg-surface-sunken text-sm text-ink-muted shrink-0 animate-fade-up"
        >
          Still working — this can take up to 2 minutes.
        </div>
      )}
      {/* Download strip — only shown when exported (errors show in the top banner) */}
      {!agentError && downloadUrl && phase === "exported" && (
        <div className="px-4 py-2 border-t border-surface-border bg-white flex items-center gap-3 text-sm shrink-0">
          <span className="w-2 h-2 rounded-full bg-success" />
          <span className="text-success font-medium">Export ready —</span>
          <a href={downloadUrl} download className="text-brand-600 underline font-medium">
            Download LifePRO CSV
          </a>
        </div>
      )}
    </div>
  );
}

export default function SessionPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [user] = useState(() => getUser());
  const [session, setSession] = useState<RateSession | null>(null);
  const [allSessions, setAllSessions] = useState<RateSession[]>([]);
  const [livePhase, setLivePhase] = useState<SessionPhase>("idle");
  // BUG-V2-06: Track the highest-reached phase so dots never flicker back to grey
  // when the backend emits a transient "idle" at the start of a new graph run.
  const [highWaterPhase, setHighWaterPhase] = useState<SessionPhase>("idle");

  const handleNewSession = () => {
    if (!user) return;
    const autoName = `Session ${new Date().toLocaleDateString("en-US", { month: "short", day: "numeric" })}`;
    const s = createSession(autoName, "rate_extraction_agent", user.id, user.name);
    router.push(`/session/${s.id}`);
  };

  useEffect(() => {
    if (!user) { router.push("/login"); return; }
    const s = getSession(params.id);
    if (!s) { router.push("/dashboard"); return; }
    setSession(s);
    // Only show this user's sessions in sidebar
    setAllSessions(getSessions().filter((x) => x.userId === user.id));
  }, [params.id, user, router]);

  const handleSignOut = () => { signOut(); router.push("/login"); };

  if (!user || !session) return null;

  const myPhase = (() => {
    // BUG-V2-06: Use the highest-water-mark phase to prevent dots flickering back to grey.
    // Priority: livePhase (most up-to-date) → highWaterPhase (non-regressing) → session.phase (DB)
    const candidate = (livePhase && livePhase !== "idle" ? livePhase : null)
      ?? (highWaterPhase && highWaterPhase !== "idle" ? highWaterPhase : null)
      ?? session.phase;
    return candidate as SessionPhase;
  })();

  return (
    <div className="flex h-screen bg-white overflow-hidden">
      {/* ── Left sidebar ─────────────────────────────────────────────────── */}
      <aside className="w-64 flex flex-col border-r border-surface-border bg-surface-raised shrink-0">
        {/* EXL Brand masthead — Midnight Blue per nav spec */}
        <div
          className="px-4 py-3 border-b border-black/20 flex items-center gap-2.5 shrink-0"
          style={{ backgroundColor: EXL_MIDNIGHT }}
        >
          {/* EXL wordmark: orange accent square + product name */}
          <div
            className="w-7 h-7 flex items-center justify-center shrink-0"
            style={{ backgroundColor: EXL_ORANGE, borderRadius: "4px" }}
          >
            <svg className="w-3.5 h-3.5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          </div>
          <div className="flex flex-col min-w-0">
            <span
              className="text-xs font-bold text-white uppercase tracking-widest leading-none"
              style={{ letterSpacing: "0.08em", fontSize: "9px" }}
            >
              EXL Service
            </span>
            <span
              className="text-sm font-medium text-white truncate leading-tight"
              style={{ letterSpacing: EXL_LETTER_SPACING, color: EXL_LIGHT_BLUE }}
            >
              Rate Extraction
            </span>
          </div>
        </div>

        {/* New session button */}
        <div className="px-3 py-3 border-b border-surface-border">
          <button
            onClick={handleNewSession}
            className="w-full btn-primary py-2 text-xs gap-1.5"
          >
            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
            </svg>
            New session
          </button>
        </div>

        {/* Session list */}
        <nav className="flex-1 overflow-y-auto py-2">
          {allSessions.length === 0 ? (
            <p className="px-4 py-3 text-xs text-ink-faint">No sessions yet.</p>
          ) : (
            allSessions.map((s, i) => (
              <Link
                key={s.id}
                href={`/session/${s.id}`}
                className={`flex items-start gap-2.5 px-3 py-2.5 mx-1 rounded-lg transition-all animate-slide-in-left ${
                  s.id === session.id
                    ? "text-ink"
                    : "text-ink-muted hover:bg-surface-sunken hover:text-ink"
                }`}
                style={{
                  animationDelay: `${i * 25}ms`,
                  ...(s.id === session.id ? {
                    backgroundColor: EXL_LIGHT_BLUE,
                    borderLeft: `2px solid ${EXL_ORANGE}`,
                    paddingLeft: "10px",
                  } : {}),
                }}
              >
                <span className={`w-2 h-2 rounded-full shrink-0 mt-1 ${PHASE_DOT[s.phase as SessionPhase]}`} />
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-medium truncate">{s.name}</p>
                  {ACTIVE_PHASES.includes(s.phase as SessionPhase) || TERMINAL_PHASES.includes(s.phase as SessionPhase) ? (
                    <p className={`text-[11px] mt-0.5 ${
                      s.phase === "error"    ? "text-danger" :
                      s.phase === "exported" ? "text-success" :
                      "text-brand-500"
                    }`}>
                      {PHASE_LABEL[s.phase as SessionPhase]}
                    </p>
                  ) : (
                    <p className="text-[11px] mt-0.5 text-ink-faint">
                      {fmt(s.createdAt)}
                    </p>
                  )}
                </div>
              </Link>
            ))
          )}
        </nav>

        {/* Footer — user identity + dashboard link */}
        <div className="border-t border-surface-border px-3 py-3 flex flex-col gap-1">
          <Link href="/dashboard" className="btn-ghost text-xs justify-start gap-2">
            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h16M4 18h7" />
            </svg>
            All sessions
          </Link>
          <div className="flex items-center gap-2 px-2 py-1.5">
            <div
              className="w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold shrink-0"
              style={{ backgroundColor: EXL_MIDNIGHT, color: "#fff" }}
            >
              {user.name.charAt(0).toUpperCase()}
            </div>
            <span className="text-xs text-ink-muted flex-1 truncate">{user.name}</span>
            <button onClick={handleSignOut} title="Sign out" className="text-ink-faint hover:text-danger transition-colors">
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
            </button>
          </div>
        </div>
      </aside>

      {/* ── Main area ────────────────────────────────────────────────────── */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Session header — EXL Midnight Blue masthead */}
        <header
          className="px-5 py-2.5 border-b border-black/20 flex items-center gap-4 shrink-0"
          style={{ backgroundColor: EXL_MIDNIGHT }}
        >
          <div className="flex items-center gap-2 min-w-0">
            <div className={`w-2 h-2 rounded-full shrink-0 ${PHASE_DOT[myPhase]}`} />
            <h1
              className="font-medium text-white text-sm truncate"
              style={{ letterSpacing: EXL_LETTER_SPACING }}
            >
              {session.name}
            </h1>
            {session.fileNames?.length > 0 && (
              <span className="text-xs truncate hidden sm:block" style={{ color: EXL_LIGHT_BLUE }}>
                · {session.fileNames[0]}
              </span>
            )}
          </div>
          <div className="flex-1 flex justify-center">
            <PhaseTimeline phase={myPhase} />
          </div>
          <div className="flex items-center gap-2 shrink-0" />
        </header>

        {/* Chat */}
        <ChatPanel
          session={session}
          onPhaseChange={(p) => {
            setLivePhase(p);
            // BUG-V2-06: advance the high-water mark but never go backwards
            const ORDER: SessionPhase[] = ["idle","uploading","processing","ready","parsing","plan_generating","plan_ready","extracting","review_ready","approved","exporting","exported"];
            setHighWaterPhase((prev) => {
              if (p === "error") return prev; // errors don't reset timeline
              const prevIdx = ORDER.indexOf(prev);
              const newIdx = ORDER.indexOf(p);
              return newIdx > prevIdx ? p : prev;
            });
          }}
          onSessionRename={(name) => {
            setSession((prev) => prev ? { ...prev, name } : prev);
            setAllSessions((prev) => prev.map((s) => s.id === session.id ? { ...s, name } : s));
          }}
        />
      </div>

    </div>
  );
}
