"use client";

import { useEffect, useState } from "react";

type SkillDraft = {
  id: string;
  skill_name: string;
  action: "patch" | "create";
  patch_old: string | null;
  patch_new: string | null;
  full_content: string | null;
  rationale: string | null;
  source_thread_id: string | null;
  status: "pending" | "approved" | "rejected";
  created_at: string;
};

type StatusFilter = "pending" | "approved" | "rejected";

function fmt(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

export default function SkillDraftsPage() {
  const [drafts, setDrafts]   = useState<SkillDraft[]>([]);
  const [filter, setFilter]   = useState<StatusFilter>("pending");
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState<string | null>(null);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [acting, setActing]   = useState<string | null>(null);
  const [notes, setNotes]     = useState<Record<string, string>>({});

  const load = async (status: StatusFilter) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/admin/skill-drafts?status=${status}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to load");
      setDrafts(data.drafts ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Load failed");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(filter); }, [filter]);

  const act = async (id: string, action: "approve" | "reject") => {
    setActing(id);
    try {
      const res = await fetch(`/api/admin/skill-drafts/${id}/${action}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reviewer_notes: notes[id] || "" }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || `${action} failed`);
      setDrafts((prev) => prev.filter((d) => d.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : `${action} failed`);
    } finally {
      setActing(null);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-ink">Skill Drafts</h1>
          <p className="text-sm text-ink-muted mt-0.5">
            Review and approve agent-proposed skill improvements
          </p>
        </div>

        {/* Filter tabs */}
        <div className="flex gap-0.5 bg-surface-sunken border border-surface-border rounded-lg p-1">
          {(["pending", "approved", "rejected"] as StatusFilter[]).map((s) => (
            <button
              key={s}
              onClick={() => setFilter(s)}
              className={`px-3 py-1.5 text-sm rounded-md transition-all font-medium capitalize ${
                filter === s
                  ? "bg-white text-ink shadow-sm border border-surface-border"
                  : "text-ink-muted hover:text-ink"
              }`}
            >
              {s}
            </button>
          ))}
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="rounded-lg bg-danger/10 border border-danger/20 px-3 py-2.5 text-sm text-danger">
          {error}
        </div>
      )}

      {/* Content */}
      {loading ? (
        <div className="flex items-center gap-2 text-sm text-ink-muted">
          <span className="w-2 h-2 rounded-full bg-brand-400 animate-pulse" />
          Loading drafts…
        </div>
      ) : drafts.length === 0 ? (
        <div className="card py-16 text-center">
          <p className="text-ink-muted text-sm">No {filter} drafts.</p>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          {drafts.map((draft, i) => (
            <div
              key={draft.id}
              className="card overflow-hidden animate-fade-up"
              style={{ animationDelay: `${i * 30}ms` }}
            >
              {/* Draft header row */}
              <div className="flex items-center gap-3 px-4 py-3">
                <span className={`badge ${
                  draft.action === "patch"
                    ? "bg-warning/10 border-warning/30 text-warning"
                    : "bg-brand-50 border-brand-200 text-brand-700"
                }`}>
                  {draft.action}
                </span>
                <span className="font-medium text-ink text-sm font-mono">{draft.skill_name}</span>
                <span className="text-xs text-ink-faint ml-auto">{fmt(draft.created_at)}</span>
                <button
                  onClick={() => setExpanded(expanded === draft.id ? null : draft.id)}
                  className="btn-ghost py-1 px-2 text-xs gap-1"
                >
                  {expanded === draft.id ? (
                    <>
                      <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M5 15l7-7 7 7" />
                      </svg>
                      Hide diff
                    </>
                  ) : (
                    <>
                      <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
                      </svg>
                      View diff
                    </>
                  )}
                </button>
              </div>

              {/* Rationale */}
              {draft.rationale && (
                <div className="px-4 pb-2.5 border-t border-surface-border bg-surface-raised">
                  <p className="text-xs text-ink-muted pt-2.5 leading-relaxed">{draft.rationale}</p>
                </div>
              )}

              {/* Diff / content */}
              {expanded === draft.id && (
                <div className="px-4 pb-4 flex flex-col gap-3 border-t border-surface-border">
                  {draft.action === "patch" && draft.patch_old && draft.patch_new ? (
                    <div className="grid grid-cols-2 gap-3 mt-3">
                      <div>
                        <div className="flex items-center gap-1.5 mb-1.5">
                          <div className="w-2 h-2 rounded-full bg-danger" />
                          <p className="text-xs font-semibold text-danger">Remove</p>
                        </div>
                        <pre className="text-xs bg-danger/5 border border-danger/20 rounded-lg p-3 overflow-x-auto whitespace-pre-wrap font-mono leading-relaxed">
                          {draft.patch_old}
                        </pre>
                      </div>
                      <div>
                        <div className="flex items-center gap-1.5 mb-1.5">
                          <div className="w-2 h-2 rounded-full bg-success" />
                          <p className="text-xs font-semibold text-success">Add</p>
                        </div>
                        <pre className="text-xs bg-success/5 border border-success/30 rounded-lg p-3 overflow-x-auto whitespace-pre-wrap font-mono leading-relaxed">
                          {draft.patch_new}
                        </pre>
                      </div>
                    </div>
                  ) : draft.full_content ? (
                    <div className="mt-3">
                      <p className="text-xs font-semibold text-ink-muted mb-1.5">Full content</p>
                      <pre className="text-xs bg-surface-sunken border border-surface-border rounded-lg p-3 overflow-x-auto whitespace-pre-wrap max-h-72 font-mono leading-relaxed">
                        {draft.full_content}
                      </pre>
                    </div>
                  ) : null}
                </div>
              )}

              {/* Actions — pending only */}
              {draft.status === "pending" && (
                <div className="border-t border-surface-border px-4 py-3 bg-surface-raised flex items-center gap-3">
                  <input
                    type="text"
                    placeholder="Reviewer notes (optional)"
                    value={notes[draft.id] || ""}
                    onChange={(e) => setNotes((prev) => ({ ...prev, [draft.id]: e.target.value }))}
                    className="input flex-1 py-1.5"
                  />
                  <button
                    onClick={() => act(draft.id, "approve")}
                    disabled={acting === draft.id}
                    className="btn-primary py-1.5 px-4 text-xs gap-1.5"
                  >
                    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                    </svg>
                    Approve
                  </button>
                  <button
                    onClick={() => act(draft.id, "reject")}
                    disabled={acting === draft.id}
                    className="btn-danger py-1.5 px-4 text-xs"
                  >
                    Reject
                  </button>
                </div>
              )}

              {/* Approved / rejected badge row */}
              {draft.status !== "pending" && (
                <div className="border-t border-surface-border px-4 py-2.5 bg-surface-raised">
                  <span className={`badge text-xs ${
                    draft.status === "approved"
                      ? "bg-success/10 border-success/30 text-success"
                      : "bg-danger/10 border-danger/20 text-danger"
                  }`}>
                    {draft.status}
                  </span>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
