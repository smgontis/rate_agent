"use client";

import { useEffect, useState } from "react";

type SynthesisEvent = {
  id: string;
  format_name: string;
  cluster_summary: string | null;
  draft_id: string | null;
  created_at: string;
};

function fmt(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

export default function SynthesisLogPage() {
  const [events, setEvents]           = useState<SynthesisEvent[]>([]);
  const [filterFormat, setFilterFormat] = useState("");
  const [loading, setLoading]         = useState(true);
  const [error, setError]             = useState<string | null>(null);

  const load = async (format: string) => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ limit: "50" });
      if (format) params.set("format_name", format);
      const res = await fetch(`/api/admin/synthesis-log?${params}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Load failed");
      setEvents(data.synthesis_events ?? []);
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

  return (
    <div className="flex flex-col gap-6">
      {/* Page header */}
      <div>
        <h1 className="text-xl font-bold text-ink">Synthesis Log</h1>
        <p className="text-sm text-ink-muted mt-0.5">
          Auto-synthesis events — clusters of similar corrections that generated skill drafts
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
          Loading synthesis log…
        </div>
      ) : events.length === 0 ? (
        <div className="card py-16 text-center">
          <p className="text-ink-muted text-sm">No synthesis events found.</p>
        </div>
      ) : (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-surface-border bg-surface-raised">
                <th className="px-4 py-2.5 text-left text-xs font-medium text-ink-muted uppercase tracking-wide">Format</th>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-ink-muted uppercase tracking-wide">Cluster summary</th>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-ink-muted uppercase tracking-wide">Draft ID</th>
                <th className="px-4 py-2.5 text-left text-xs font-medium text-ink-muted uppercase tracking-wide">Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-border">
              {events.map((event, i) => (
                <tr
                  key={event.id}
                  className="hover:bg-surface-raised transition-colors animate-fade-in"
                  style={{ animationDelay: `${i * 20}ms` }}
                >
                  <td className="px-4 py-3 font-mono text-xs text-ink whitespace-nowrap">
                    {event.format_name}
                  </td>
                  <td className="px-4 py-3 text-xs text-ink-muted max-w-md leading-relaxed">
                    {event.cluster_summary ?? <span className="text-ink-faint">—</span>}
                  </td>
                  <td className="px-4 py-3">
                    {event.draft_id ? (
                      <span
                        className="font-mono text-xs text-brand-600 bg-brand-50 border border-brand-100 px-1.5 py-0.5 rounded"
                        title={event.draft_id}
                      >
                        {event.draft_id.slice(0, 8)}…
                      </span>
                    ) : (
                      <span className="text-ink-faint text-xs">—</span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-xs text-ink-faint whitespace-nowrap tabular-nums">
                    {fmt(event.created_at)}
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
