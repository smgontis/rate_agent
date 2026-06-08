"use client";

import { useCallback } from "react";
import { useInterruptBridge } from "@/contexts/InterruptBridgeContext";

const APPROVE_KEYWORDS = ["approve", "yes", "confirm", "looks good", "lgtm", "ok", "okay", "export"];
const REJECT_KEYWORDS = ["reject", "cancel", "no", "wrong", "stop"];

function mapToPayload(action: string, text: string): unknown {
  const lower = text.toLowerCase().trim();

  switch (action) {
    case "confirmExtractionPlan":
      if (APPROVE_KEYWORDS.some((k) => lower === k || lower.startsWith(k + " "))) {
        return { action: "confirmed" };
      }
      return { action: "corrections", text };

    case "approveAndExport":
      if (APPROVE_KEYWORDS.some((k) => lower === k || lower.startsWith(k + " "))) {
        return { action: "approved" };
      }
      if (REJECT_KEYWORDS.some((k) => lower === k || lower.startsWith(k + " "))) {
        return { action: "rejected" };
      }
      return { action: "approved" };

    case "clarifyQuestions":
      return { answers: { "0": text } };

    case "askExtractionPreferences":
      return { answers: { rate_types: text } };

    default:
      return { action: "confirmed", text };
  }
}

export function getPlaceholder(
  action: string | null,
  hasDocuments: boolean,
  running?: boolean,
  phase?: string,
): string {
  if (action === "confirmExtractionPlan")
    return "Type a correction or confirm using the card…";
  if (action === "approveAndExport")
    return "Type 'approve' to export, or ask me about the extracted rates…";
  if (action === "clarifyQuestions")
    return "Type your answer or use the card above…";
  if (action === "askExtractionPreferences")
    return "Type your preferences or use the form above…";
  if (running)
    return "Processing… ask me anything about the extraction";
  if (phase === "exported")
    return "Extraction complete. Ask me about the results or start a new session.";
  if (!hasDocuments)
    return "Upload a rate card (PDF/Excel) to get started, or ask what I can do…";
  return "Ask me about the extraction, request changes, or click + to upload…";
}

export function useInterruptAwareInput(hasDocuments: boolean, running?: boolean, phase?: string) {
  const { getActive } = useInterruptBridge();
  const placeholder = getPlaceholder(getActive()?.action ?? null, hasDocuments, running, phase);

  const handleSubmit = useCallback(
    (text: string): boolean => {
      const active = getActive();
      if (!active) return false;
      const payload = mapToPayload(active.action, text);
      active.resolve(payload);
      return true;
    },
    [getActive]
  );

  return { placeholder, handleSubmit };
}
