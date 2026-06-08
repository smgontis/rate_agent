"use client";

import { useEffect, useCallback, useRef, useState } from "react";
import { useFrontendTool, useInterrupt, useCopilotKit } from "@copilotkit/react-core/v2";
import { useInterruptBridge } from "@/contexts/InterruptBridgeContext";
import { z } from "zod";
import { useRateSession } from "./useRateSession";
import { ClarificationCard } from "@/components/ClarificationCard";

// ---------------------------------------------------------------------------
// Interrupt value parsing helper
// ---------------------------------------------------------------------------

/**
 * Parse a raw interrupt event value into {action, args}.
 *
 * ag-ui-langgraph==0.0.22 + copilotkit==0.1.74 delivers the value in the
 * direct {action, args} form — the __copilotkit_interrupt_value__ wrapper
 * branch is retained as a safety net for older checkpoints or version changes.
 * If neither branch matches, a console.warn fires so regressions are observable.
 */
function parseInterruptValue(raw: unknown): { action?: string; args?: Record<string, unknown> } | null {
  let parsed = raw;
  if (typeof parsed === "string") {
    try { parsed = JSON.parse(parsed); } catch { return null; }
  }
  if (parsed === null || parsed === undefined) return null;
  if (parsed && typeof parsed === "object") {
    const obj = parsed as Record<string, unknown>;
    // copilotkit_interrupt wraps under __copilotkit_interrupt_value__
    if (obj.__copilotkit_interrupt_value__ && typeof obj.__copilotkit_interrupt_value__ === "object") {
      return obj.__copilotkit_interrupt_value__ as { action?: string; args?: Record<string, unknown> };
    }
    // Direct {action, args} shape — confirmed shape for ag-ui-langgraph 0.0.22
    if ("action" in obj) return obj as { action?: string; args?: Record<string, unknown> };
    // Neither branch matched — log for debugging shape regressions
    console.warn("[parseInterruptValue] unrecognised interrupt value shape:", parsed);
  }
  return null;
}

// ---------------------------------------------------------------------------
// usePersistentInterrupt — keeps the submitted chip visible after resolve()
//
// The default useInterrupt wipes its element to null the moment resolve() is
// called (setPendingEvent(null) → useMemo returns null → setInterruptElement(null)).
// The SubmittedChip painted via flushSync is wiped in the same React commit.
//
// Fix: each card accepts an optional onBeforeResolve(label) callback that runs
// just before resolve(). usePersistentInterrupt injects this callback, captures
// the chip label, then renders a frozen SubmittedChip via renderInChat:false
// after the live element goes null. The chip is cleared on next run-start.
// ---------------------------------------------------------------------------

type PersistentInterruptConfig = {
  agentId: string;
  enabled?: (event: { value: unknown }) => boolean;
  render: (props: {
    event: { value: unknown };
    resolve: (value: unknown) => void;
    onBeforeResolve: (label: string) => void;
  }) => React.ReactElement;
};

function usePersistentInterrupt(config: PersistentInterruptConfig) {
  const { copilotkit } = useCopilotKit();
  const [frozenLabel, setFrozenLabel] = useState<string | null>(null);
  // Track whether THIS hook instance currently owns the shared interrupt slot
  const ownsSlot = useRef(false);

  // Clear chip on next agent run
  useEffect(() => {
    const agent = copilotkit.getAgent(config.agentId);
    if (!agent) return;
    const sub = agent.subscribe({
      onRunStartedEvent: () => setFrozenLabel(null),
    });
    return () => sub.unsubscribe();
  }, [copilotkit, config.agentId]);

  // Adapt to useInterrupt's render signature, injecting onBeforeResolve
  const adaptedRender = useCallback(
    (props: { event: { value: unknown }; result: unknown; resolve: (v: unknown) => void }) => {
      return config.render({
        event: props.event,
        resolve: props.resolve,
        onBeforeResolve: setFrozenLabel,
      });
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [config.render],
  );

  const liveElement = useInterrupt({
    agentId: config.agentId,
    enabled: config.enabled,
    render: adaptedRender,
    renderInChat: false,
  });

  // After resolve, liveElement is null — show frozen chip instead
  const displayed =
    liveElement !== null && liveElement !== undefined
      ? liveElement
      : frozenLabel !== null
        ? <SubmittedChip label={frozenLabel} />
        : null;

  useEffect(() => {
    if (displayed !== null) {
      ownsSlot.current = true;
      copilotkit.setInterruptElement(displayed);
    } else if (ownsSlot.current) {
      // Only clear the slot if we were the one who set it
      ownsSlot.current = false;
      copilotkit.setInterruptElement(null);
    }
  }, [copilotkit, displayed]);
}

// ---------------------------------------------------------------------------
// Schema types for tool parameters
// ---------------------------------------------------------------------------

const ConfirmPlanSchema = z.object({
  plan: z.unknown(),
  correction_count: z.number().optional(),
});

const ApproveExportSchema = z.object({
  flagged_count: z.number(),
  total_rows: z.number(),
});

const ClarifyingQuestionsSchema = z.object({
  questions: z.array(
    z.object({
      question_id: z.string(),
      question: z.string(),
      question_type: z.enum(["confirmation", "resolution"]).optional(),
      field: z.string().optional(),
      proposed_value: z.string().optional(),
      required: z.boolean().optional(),
      table_id: z.string().optional(),
      context: z.string().optional(),
      options: z.array(z.string()).optional(),
    })
  ),
});

const MidExtractionQuestionSchema = z.object({
  question_id: z.string(),
  question: z.string(),
  table_id: z.string().optional(),
  context: z.string().optional(),
});

const SourcePreviewRequestSchema = z.object({
  provenance_id: z.string(),
});

// Summary chip shown after a HITL card is submitted
function SubmittedChip({ label }: { label: string }) {
  return (
    <div className="card px-4 py-2 text-xs text-ink-muted flex items-center gap-2">
      <span className="w-1.5 h-1.5 rounded-full bg-success shrink-0" />
      {label}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Plan confirmation interrupt — registers bridge only, UI is on ExtractionPlanCard
// ---------------------------------------------------------------------------

function PlanConfirmationBridge({
  resolve,
}: {
  resolve: (value: unknown) => void;
}) {
  const { registerInterrupt, clearInterrupt } = useInterruptBridge();
  useEffect(() => {
    registerInterrupt({ action: "confirmExtractionPlan", resolve });
    return () => clearInterrupt("confirmExtractionPlan");
  }, [registerInterrupt, clearInterrupt, resolve]);
  return null;
}

function usePlanConfirmation() {
  usePersistentInterrupt({
    agentId: "rate_extraction_agent",
    enabled: (event) => {
      const parsed = parseInterruptValue(event?.value);
      return parsed?.action === "confirmExtractionPlan";
    },
    render: ({ resolve }) => <PlanConfirmationBridge resolve={resolve} />,
  });
}

// ---------------------------------------------------------------------------
// Approval interrupt — registers bridge only, UI is on RateTable
// ---------------------------------------------------------------------------

function ApprovalBridge({
  resolve,
}: {
  resolve: (value: unknown) => void;
}) {
  const { registerInterrupt, clearInterrupt } = useInterruptBridge();
  useEffect(() => {
    registerInterrupt({ action: "approveAndExport", resolve });
    return () => clearInterrupt("approveAndExport");
  }, [registerInterrupt, clearInterrupt, resolve]);
  return null;
}

function useApprovalInterrupt() {
  usePersistentInterrupt({
    agentId: "rate_extraction_agent",
    enabled: (event) => {
      const parsed = parseInterruptValue(event?.value);
      return parsed?.action === "approveAndExport";
    },
    render: ({ resolve }) => <ApprovalBridge resolve={resolve} />,
  });
}

// ---------------------------------------------------------------------------
// Clarifying questions (batch) interrupt
// ---------------------------------------------------------------------------

function ClarifyingQuestionsCard({
  event,
  resolve,
  onBeforeResolve,
}: {
  event: { value: unknown };
  resolve: (value: unknown) => void;
  onBeforeResolve: (label: string) => void;
}) {
  const { registerInterrupt, clearInterrupt } = useInterruptBridge();
  useEffect(() => {
    registerInterrupt({ action: "clarifyQuestions", resolve });
    return () => clearInterrupt("clarifyQuestions");
  }, [registerInterrupt, clearInterrupt, resolve]);

  const parsed = parseInterruptValue(event.value);
  const { questions } = (parsed?.args ?? {}) as z.infer<typeof ClarifyingQuestionsSchema>;

  const cardContext = questions?.[0]?.table_id
    ? `Table ${questions[0].table_id}`
    : undefined;

  return (
    <ClarificationCard
      questions={(questions ?? []).map((q) => ({
        question_id: q.question_id,
        question: q.question,
        question_type: q.question_type,
        field: q.field,
        proposed_value: q.proposed_value,
        required: q.required,
        context: q.context,
        table_id: q.table_id,
        options: q.options,
      }))}
      cardContext={cardContext}
      onSubmit={(answers) => {
        const summary = Object.values(answers).filter(Boolean).join(" · ");
        onBeforeResolve(`Answered: ${summary || "submitted"}`);
        resolve({ answers });
      }}
    />
  );
}

function useClarifyingQuestionsInterrupt() {
  usePersistentInterrupt({
    agentId: "rate_extraction_agent",
    enabled: (event) => {
      const parsed = parseInterruptValue(event?.value);
      return parsed?.action === "clarifyQuestions";
    },
    render: ({ event, resolve, onBeforeResolve }) => <ClarifyingQuestionsCard event={event} resolve={resolve} onBeforeResolve={onBeforeResolve} />,
  });
}

// ---------------------------------------------------------------------------
// Mid-extraction question interrupt
// ---------------------------------------------------------------------------

function useMidExtractionInterrupt() {
  usePersistentInterrupt({
    agentId: "rate_extraction_agent",
    enabled: (event) => {
      const parsed = parseInterruptValue(event?.value);
      return parsed?.action === "askMidExtractionQuestion";
    },
    render: ({ event, resolve, onBeforeResolve }) => {
      const parsed = parseInterruptValue(event.value);
      const { question_id, question, table_id, context } =
        ((parsed?.args ?? {}) as z.infer<typeof MidExtractionQuestionSchema>);
      return (
        <div className="card p-4 max-w-md">
          <h4 className="font-semibold text-ink text-sm mb-2">
            Extraction paused — clarification needed
            {table_id && <span className="ml-1 text-xs text-ink-faint">(Table {table_id})</span>}
          </h4>
          {context && <p className="text-xs text-ink-muted mb-2">{context}</p>}
          <p className="text-sm text-warning mb-3">{question}</p>
          <form
            className="flex gap-2"
            onSubmit={(e) => {
              e.preventDefault();
              const input = (e.currentTarget.elements.namedItem("answer") as HTMLInputElement);
              if (input.value.trim()) {
                onBeforeResolve(`Answered: "${input.value.trim()}"`);
                resolve({ question_id, answer: input.value.trim() });
              }
            }}
          >
            <input
              name="answer"
              type="text"
              required
              className="input flex-1"
            />
            <button type="submit" className="btn-primary">
              Answer
            </button>
          </form>
        </div>
      );
    },
  });
}

// ---------------------------------------------------------------------------
// Source preview frontend tool — reads from agent sidecar state directly
// ---------------------------------------------------------------------------

function useSourcePreviewTool() {
  const { sidecar } = useRateSession();

  useFrontendTool({
    agentId: "rate_extraction_agent",
    name: "requestSourcePreview",
    description:
      "Look up and render the source location for a rate cell by its provenance_id.",
    parameters: SourcePreviewRequestSchema,
    handler: async ({ provenance_id }) => {
      const record = (sidecar as Record<string, unknown>)[provenance_id];
      window.dispatchEvent(
        new CustomEvent("sourcePreviewResolved", {
          detail: { provenance_id, record: record ?? null },
        })
      );
      return record ?? { provenance_id, error: "Provenance record not found" };
    },
  });
}

// ---------------------------------------------------------------------------
// Clarifying questions batch frontend tool
// ---------------------------------------------------------------------------

function useClarifyingQuestionsTool() {
  useFrontendTool({
    agentId: "rate_extraction_agent",
    name: "askClarifyingQuestions",
    description: "Present a batch of clarifying questions to the actuary before building the extraction plan.",
    parameters: ClarifyingQuestionsSchema,
    handler: async ({ questions }) => {
      return { acknowledged: true, count: questions.length };
    },
  });
}

// ---------------------------------------------------------------------------
// Mid-extraction question frontend tool
// ---------------------------------------------------------------------------

function useMidExtractionQuestionTool() {
  useFrontendTool({
    agentId: "rate_extraction_agent",
    name: "askMidExtractionQuestion",
    description: "Pause mid-extraction and ask the actuary a single clarifying question about an unknown mapping.",
    parameters: MidExtractionQuestionSchema,
    handler: async (params) => {
      return { acknowledged: true, question_id: params.question_id };
    },
  });
}

// ---------------------------------------------------------------------------
// Plan reuse interrupt — registers bridge only, UI is on PlanReuseCard
// ---------------------------------------------------------------------------

function PlanReuseBridge({
  resolve,
  args,
}: {
  resolve: (value: unknown) => void;
  args?: Record<string, unknown>;
}) {
  const { registerInterrupt, clearInterrupt } = useInterruptBridge();
  useEffect(() => {
    registerInterrupt({ action: "applyPlanToSheet", args, resolve });
    return () => clearInterrupt("applyPlanToSheet");
  }, [registerInterrupt, clearInterrupt, resolve, args]);
  return null;
}

function usePlanReuseInterrupt() {
  usePersistentInterrupt({
    agentId: "rate_extraction_agent",
    enabled: (event) => {
      const parsed = parseInterruptValue(event?.value);
      return parsed?.action === "applyPlanToSheet";
    },
    render: ({ resolve, event }) => {
      const parsed = parseInterruptValue(event.value);
      return <PlanReuseBridge resolve={resolve} args={parsed?.args} />;
    },
  });
}

// ---------------------------------------------------------------------------
// Main export — call unconditionally at page level
// ---------------------------------------------------------------------------

export function useAgentActions() {
  // All hooks called unconditionally — CopilotKit v2 requirement
  usePlanConfirmation();
  useApprovalInterrupt();
  useClarifyingQuestionsInterrupt();
  useMidExtractionInterrupt();
  usePlanReuseInterrupt();
  useSourcePreviewTool();
  useClarifyingQuestionsTool();
  useMidExtractionQuestionTool();
}
