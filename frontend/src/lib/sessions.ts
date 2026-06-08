"use client";

export type { Phase } from "@/lib/phases";

// SessionPhase extends the backend Phase enum with frontend-only upload states.
export type SessionPhase =
  | import("@/lib/phases").Phase
  | "uploading"
  | "processing"
  | "ready";

export interface RateSession {
  id: string;          // threadId / UUID
  name: string;
  agentType: string;   // e.g. "rate_extraction_agent"
  userId: string;
  userName: string;
  createdAt: string;   // ISO string
  phase: SessionPhase;
  s3Keys: string[];
  fileNames: string[];
  downloadUrl?: string;
  error?: string;
}

const KEY = "rea_sessions";

// Fire-and-forget upsert to the backend session registry.
// Called only when recovery-relevant fields (phase, s3Keys, fileNames) are present.
// Errors are swallowed — backend unavailability must never interrupt the session workflow.
function postToBackend(session: RateSession): void {
  fetch("/api/sessions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      thread_id: session.id,
      user_id: session.userId,
      name: session.name,
      user_name: session.userName,
      agent_type: session.agentType,
      phase: session.phase,
      file_names: session.fileNames,
      s3_keys: session.s3Keys,
    }),
  }).catch((err) => console.warn("[sessions] backend upsert failed:", err));
}

export function getSessions(): RateSession[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as RateSession[]) : [];
  } catch {
    return [];
  }
}

export function getSession(id: string): RateSession | undefined {
  return getSessions().find((s) => s.id === id);
}

export function saveSession(session: RateSession): void {
  const all = getSessions().filter((s) => s.id !== session.id);
  localStorage.setItem(KEY, JSON.stringify([session, ...all]));
  postToBackend(session);
}

export function deleteSession(id: string): void {
  const all = getSessions().filter((s) => s.id !== id);
  localStorage.setItem(KEY, JSON.stringify(all));
}

export function createSession(
  name: string,
  agentType: string,
  userId: string,
  userName: string
): RateSession {
  const session: RateSession = {
    id: crypto.randomUUID(),
    name,
    agentType,
    userId,
    userName,
    createdAt: new Date().toISOString(),
    phase: "idle",
    s3Keys: [],
    fileNames: [],
  };
  saveSession(session);
  return session;
}

export function updateSession(id: string, patch: Partial<RateSession>): void {
  const session = getSession(id);
  if (!session) return;
  saveSession({ ...session, ...patch });
}
