"use client";

import { useEffect, useState, useMemo } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { getUser, signOut } from "@/lib/auth";
import { getSessions, saveSession, deleteSession, createSession, type RateSession, type SessionPhase } from "@/lib/sessions";
import { EXL_MIDNIGHT, EXL_ORANGE, EXL_LIGHT_BLUE, EXL_LETTER_SPACING } from "@/lib/exl-brand";

const PHASE_LABELS: Record<SessionPhase, string> = {
  idle:            "Idle",
  uploading:       "Uploading",
  processing:      "Processing",
  ready:           "Ready",
  parsing:         "Parsing",
  plan_generating: "Generating plan",
  plan_ready:      "Plan Ready",
  extracting:      "Extracting",
  review_ready:    "Review",
  approved:        "Approved",
  exporting:       "Exporting",
  exported:        "Exported",
  error:           "Error",
};

const PHASE_BADGE: Record<SessionPhase, string> = {
  idle:            "badge bg-surface-sunken border-surface-border text-ink-muted",
  uploading:       "badge bg-brand-50 border-brand-200 text-brand-700",
  processing:      "badge bg-brand-50 border-brand-200 text-brand-700",
  ready:           "badge bg-success/10 border-success/30 text-success",
  parsing:         "badge bg-brand-50 border-brand-200 text-brand-700",
  plan_generating: "badge bg-brand-50 border-brand-200 text-brand-700",
  plan_ready:      "badge bg-warning/10 border-warning/30 text-warning",
  extracting:      "badge bg-brand-50 border-brand-200 text-brand-700",
  review_ready:    "badge bg-warning/10 border-warning/30 text-warning",
  approved:        "badge bg-success/10 border-success/30 text-success",
  exporting:       "badge bg-brand-50 border-brand-200 text-brand-700",
  exported:        "badge bg-success/10 border-success/30 text-success",
  error:           "badge bg-danger/10 border-danger/20 text-danger",
};

function fmt(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", {
    month: "short", day: "numeric", year: "numeric",
    hour: "2-digit", minute: "2-digit",
  });
}

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<ReturnType<typeof getUser>>(null);
  const [sessions, setSessions] = useState<RateSession[]>([]);
  const [search, setSearch] = useState("");
  const [deleting, setDeleting] = useState<string | null>(null);

  const handleNewSession = () => {
    if (!user) return;
    const autoName = `Session ${new Date().toLocaleDateString("en-US", { month: "short", day: "numeric" })}`;
    const s = createSession(autoName, "rate_extraction_agent", user.id, user.name);
    router.push(`/session/${s.id}`);
  };

  useEffect(() => {
    const u = getUser();
    if (!u) { router.push("/login"); return; }
    setUser(u);
    // Fast path — render localStorage sessions immediately
    const local = getSessions();
    setSessions(local);
    // Async path — fetch from backend and merge (server wins on recovery fields)
    (async () => {
      try {
        const res = await fetch(`/api/sessions?user_id=${encodeURIComponent(u.id)}`);
        if (!res.ok) return;
        const data = await res.json();
        if (data.source !== "database" || !Array.isArray(data.sessions)) return;
        const serverSessions: RateSession[] = data.sessions.map((row: Record<string, unknown>) => ({
          id: row.thread_id as string,
          name: row.name as string,
          agentType: row.agent_type as string,
          userId: row.user_id as string,
          userName: row.user_name as string,
          createdAt: row.created_at as string,
          phase: row.phase as RateSession["phase"],
          s3Keys: (row.s3_keys as string[]) ?? [],
          fileNames: (row.file_names as string[]) ?? [],
        }));
        if (serverSessions.length === 0) return;
        // Merge: server wins on phase/s3Keys/fileNames for matching thread_id
        const localMap = new Map(local.map((s) => [s.id, s]));
        for (const srv of serverSessions) {
          const existing = localMap.get(srv.id);
          if (existing) {
            localMap.set(srv.id, {
              ...existing,
              phase: srv.phase,
              s3Keys: srv.s3Keys,
              fileNames: srv.fileNames,
            });
          } else {
            localMap.set(srv.id, srv);
          }
        }
        const merged = Array.from(localMap.values()).sort(
          (a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()
        );
        merged.forEach(saveSession);
        setSessions(merged);
      } catch (err) {
        console.warn("[dashboard] backend session fetch failed:", err);
      }
    })();
  }, [router]);

  const filtered = useMemo(() => {
    const q = search.toLowerCase();
    return sessions.filter(
      (s) =>
        s.name.toLowerCase().includes(q) ||
        s.userName.toLowerCase().includes(q) ||
        s.agentType.toLowerCase().includes(q)
    );
  }, [sessions, search]);

  const handleDelete = async (id: string) => {
    setDeleting(id);
    try {
      const res = await fetch(`/api/session/${encodeURIComponent(id)}`, { method: "DELETE" });
      if (!res.ok) throw new Error(`Delete failed: ${res.status}`);
    } catch (err) {
      console.error("[dashboard] delete session failed:", err);
      setDeleting(null);
      return;
    }
    deleteSession(id);
    setSessions(getSessions());
    setDeleting(null);
  };

  const handleSignOut = () => {
    signOut();
    router.push("/login");
  };

  if (!user) return null;

  return (
    <div className="min-h-screen bg-surface-sunken">
      {/* Top nav — EXL Midnight Blue masthead */}
      <header className="border-b border-black/20 px-6 py-3 flex items-center justify-between" style={{ backgroundColor: EXL_MIDNIGHT }}>
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded flex items-center justify-center" style={{ backgroundColor: EXL_ORANGE }}>
            <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          </div>
          <div className="flex flex-col">
            <span className="text-white font-bold uppercase leading-none" style={{ fontSize: "9px", letterSpacing: "0.08em" }}>EXL Service</span>
            <span className="font-medium text-white text-sm leading-tight" style={{ letterSpacing: EXL_LETTER_SPACING, color: EXL_LIGHT_BLUE }}>Rate Extraction Agent</span>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-sm" style={{ color: EXL_LIGHT_BLUE }}>{user.name}</span>
          <button
            onClick={handleSignOut}
            className="text-xs font-medium transition-colors"
            style={{ color: EXL_LIGHT_BLUE }}
            onMouseEnter={e => (e.currentTarget.style.color = EXL_ORANGE)}
            onMouseLeave={e => (e.currentTarget.style.color = EXL_LIGHT_BLUE)}
          >Sign out</button>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-8">
        {/* Page header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-light text-ink" style={{ letterSpacing: "-0.01em" }}>Sessions</h1>
            <p className="text-sm text-ink-muted mt-0.5" style={{ fontWeight: 300 }}>All rate extraction sessions across users</p>
          </div>
          <button onClick={handleNewSession} className="btn-primary gap-2">
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
            </svg>
            New session
          </button>
        </div>

        {/* Stats bar */}
        {sessions.length > 0 && (() => {
          const inProgress = sessions.filter(
            (s) => ["uploading","processing","parsing","plan_ready","extracting","review_ready","approved"].includes(s.phase)
          ).length;
          const errors   = sessions.filter((s) => s.phase === "error").length;
          const exported = sessions.filter((s) => s.phase === "exported").length;
          return (
            <div className="grid grid-cols-4 gap-3 mb-6">
              {[
                { label: "Total sessions",  value: sessions.length,  color: "text-ink",    bg: "bg-white" },
                { label: "In progress",     value: inProgress,       color: "text-brand-600", bg: "bg-brand-50" },
                { label: "Exported",        value: exported,         color: "text-success", bg: "bg-success/5" },
                { label: "Errors",          value: errors,           color: "text-danger",  bg: "bg-danger/5" },
              ].map((stat) => (
                <div key={stat.label} className={`rounded-lg border border-surface-border ${stat.bg} px-4 py-3`}>
                  <p className={`text-2xl font-bold font-mono ${stat.color}`}>{stat.value}</p>
                  <p className="text-xs text-ink-muted mt-0.5">{stat.label}</p>
                </div>
              ))}
            </div>
          );
        })()}

        {/* Search */}
        <div className="relative mb-4 max-w-sm">
          <svg className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-ink-faint" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-4.35-4.35M17 11A6 6 0 1 1 5 11a6 6 0 0 1 12 0z" />
          </svg>
          <input
            type="search"
            className="input pl-9"
            placeholder="Search by name, user, or agent type…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        {/* Table */}
        <div className="card overflow-hidden">
          {filtered.length === 0 ? (
            <div className="py-16 text-center flex flex-col items-center gap-4">
              {sessions.length === 0 ? (
                <>
                  <div className="w-12 h-12 rounded-full bg-brand-50 flex items-center justify-center">
                    <svg className="w-6 h-6 text-brand-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z" />
                    </svg>
                  </div>
                  <div>
                    <p className="text-sm font-medium text-ink">No sessions yet</p>
                    <p className="text-xs text-ink-muted mt-1 max-w-xs mx-auto">
                      Upload a PDF or Excel rate card and the agent will extract rates, build an extraction plan for your review, and export to LifePRO CSV.
                    </p>
                  </div>
                  <button onClick={handleNewSession} className="btn-primary text-sm px-4 py-2">
                    + Create first session
                  </button>
                </>
              ) : (
                <p className="text-ink-muted text-sm">No sessions match your search.</p>
              )}
            </div>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-surface-border bg-surface-raised">
                  <th className="text-left px-4 py-3 font-medium text-ink-muted">Session name</th>
                  <th className="text-left px-4 py-3 font-medium text-ink-muted">Created by</th>
                  <th className="text-left px-4 py-3 font-medium text-ink-muted">Agent</th>
                  <th className="text-left px-4 py-3 font-medium text-ink-muted">Status</th>
                  <th className="text-left px-4 py-3 font-medium text-ink-muted">Created</th>
                  <th className="px-4 py-3" />
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-border">
                {filtered.map((s, i) => (
                  <tr
                    key={s.id}
                    className="hover:bg-surface-raised transition-colors animate-fade-in"
                    style={{ animationDelay: `${i * 30}ms` }}
                  >
                    <td className="px-4 py-3 font-medium text-ink">{s.name}</td>
                    <td className="px-4 py-3 text-ink-muted">{s.userName}</td>
                    <td className="px-4 py-3">
                      <span className="font-mono text-xs text-ink-muted bg-surface-sunken px-1.5 py-0.5 rounded">
                        {s.agentType}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className={PHASE_BADGE[s.phase]}>
                        {PHASE_LABELS[s.phase]}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-ink-muted tabular-nums">{fmt(s.createdAt)}</td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2 justify-end">
                        <Link
                          href={`/session/${s.id}`}
                          className="btn-primary py-1 px-3 text-xs"
                        >
                          Open
                        </Link>
                        <button
                          onClick={() => handleDelete(s.id)}
                          disabled={deleting === s.id}
                          className="btn-ghost py-1 px-2 text-xs text-danger hover:text-danger disabled:opacity-50"
                          title="Delete session"
                        >
                          {deleting === s.id ? "…" : (
                            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                              <path strokeLinecap="round" strokeLinejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                            </svg>
                          )}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </main>

    </div>
  );
}
