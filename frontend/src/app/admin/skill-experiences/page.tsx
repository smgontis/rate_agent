"use client";

import { useEffect, useState } from "react";

type SkillExperience = {
  id: string;
  thread_id: string;
  format_guess: string | null;
  corrections: number | null;
  outcome: string | null;
  tool_call_count: number | null;
  user_id: string | null;
  created_at: string;
};

function fmt(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

const OUTCOME_STYLE: Record<string, string> = {
  success:   "badge bg-success/10 border-success/30 text-success",
  failed:    "badge bg-danger/10 border-danger/20 text-danger",
  abandoned: "badge bg-warning/10 border-warning/30 text-warning",
};

export default function SkillExperiencesPage() {
  const [experiences, setExperiences] = useState<SkillExperience[]>([]);
  const [filterFormat, setFilterFormat] = useState("");
  const [loading, setLoading]         = useState(true);
  const [error, setError]             = useState<string | null>(null);

  const load = async (format: string) => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ limit: "50" });
      if (format) params.set("format_name", format);
      const res = await fetch(`/api/admin/skill-experiences?${params}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Load failed");
      setExperiences(data.experiences ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Load failed");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(""); }, []);

  const handleFilter = (e: React.FormEvent) => {
    e.preventDefault();
    load(filterFormat);
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this experience record?")) return;
    await fetch(`/api/admin/skill-experiences/${id}`, { method: "DELETE" });
    setExperiences((prev) => prev.filter((e) => e.id !== id));
  };

  return (
    <div className="flex flex-col gap-6">
      {/* Page header */}
      <div>
        <h1 className="text-xl font-bold text-ink">Skill Experiences</h1>
        <p className="text-sm text-ink-muted mt-0.5">
          Learning signals captured from completed extraction sessions
        </p>
      </div>

      {/* Filter bar */}
      <form onSubmit={handleFilter} className="flex gap-2 items-center">
        <div className="relative">
          <svg className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-ink-faint" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-4.35-4.35M17 11A6 6 0 1 1 5 11a6 6 0 0 1 12 0z" />
          </svg>
          <input
            type="text"
            placeholder="Filter by format name…"
            value={filterFormat}
            onChange={(e) => setFilterFormat(e.target.value)}
            className="input pl-8 py-1.5 w-56 text-sm"
          />
        </div>
        <button type="submit" className="btn-ghost py-1.5 px-3 text-sm">
          Search
        </button>
        {filterFormat && (
          <button
            type="button"
            onClick={() => { setFilterFormat(""); load(""); }}
            className="btn-ghost-danger py-1.5 px-3 text-sm"
          >
            Clear
          </button>
        )}
      </form>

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
          Loading experiences…
        </div>
      ) : experiences.length === 0 ? (
        <div className="card py-16 text-center">
          <p className="text-ink-muted text-sm">No experiences found.</p>
        </div>
      ) : (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-surface-border bg-surface-raised">
                <th className="px-4 py-2.5 text-left text-xs font-medium text-ink-muted uppercase tracking-wide">Format</th>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-ink-muted uppercase tracking-wide">Outcome</th>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-ink-muted uppercase tracking-wide">Corrections</th>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-ink-muted uppercase tracking-wide">Tool calls</th>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-ink-muted uppercase tracking-wide">User</th>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-ink-muted uppercase tracking-wide">Date</th>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-ink-muted uppercase tracking-wide">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-border">
              {experiences.map((exp, i) => (
                <tr
                  key={exp.id}
                  className="hover:bg-surface-raised transition-colors animate-fade-in"
                  style={{ animationDelay: `${i * 20}ms` }}
                >
                  <td className="px-4 py-3 font-mono text-xs text-ink whitespace-nowrap">
                    {exp.format_guess ?? <span className="text-ink-faint">unknown</span>}
                  </td>
                  <td className="px-4 py-3">
                    {exp.outcome ? (
                      <span className={OUTCOME_STYLE[exp.outcome] ?? "badge bg-surface-sunken border-surface-border text-ink-muted"}>
                        {exp.outcome}
                      </span>
                    ) : (
                      <span className="text-ink-faint text-xs">—</span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-xs font-mono tabular-nums text-ink-muted">
                    {exp.corrections ?? "—"}
                  </td>
                  <td className="px-4 py-3 text-xs font-mono tabular-nums text-ink-muted">
                    {exp.tool_call_count ?? "—"}
                  </td>
                  <td className="px-4 py-3 text-xs font-mono text-ink-faint">
                    {exp.user_id
                      ? <span title={exp.user_id}>{exp.user_id.slice(0, 8)}…</span>
                      : <span className="text-ink-faint">—</span>
                    }
                  </td>
                  <td className="px-4 py-3 text-xs text-ink-faint whitespace-nowrap tabular-nums">
                    {fmt(exp.created_at)}
                  </td>
                  <td className="px-4 py-3">
                    <button
                      onClick={() => handleDelete(exp.id)}
                      className="btn-ghost-danger py-1 px-2 text-xs"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
