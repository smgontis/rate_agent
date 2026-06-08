"use client";

import { useEffect, useState } from "react";

type DriftAlert = {
  id: string;
  format_name: string;
  alert_type: string;
  severity: "critical" | "warning" | "info";
  metric_value: number | null;
  metric_detail: string | null;
  resolved: boolean;
  created_at: string;
  resolved_at: string | null;
};

function fmt(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

const SEVERITY_BADGE: Record<DriftAlert["severity"], string> = {
  critical: "bg-danger/10 border-danger/20 text-danger",
  warning:  "bg-warning/10 border-warning/30 text-warning",
  info:     "bg-brand-50 border-brand-200 text-brand-700",
};

const SEVERITY_BAR: Record<DriftAlert["severity"], string> = {
  critical: "bg-danger",
  warning:  "bg-warning",
  info:     "bg-brand-400",
};

export default function DriftAlertsPage() {
  const [alerts, setAlerts]         = useState<DriftAlert[]>([]);
  const [showResolved, setShowResolved] = useState(false);
  const [loading, setLoading]       = useState(true);
  const [error, setError]           = useState<string | null>(null);
  const [resolving, setResolving]   = useState<string | null>(null);

  const load = async (resolved: boolean) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/admin/drift-alerts?resolved=${resolved}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Load failed");
      setAlerts(data.alerts ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Load failed");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(showResolved); }, [showResolved]);

  const resolve = async (id: string) => {
    setResolving(id);
    try {
      const res = await fetch(`/api/admin/drift-alerts/${id}/resolve`, { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Resolve failed");
      setAlerts((prev) => prev.filter((a) => a.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Resolve failed");
    } finally {
      setResolving(null);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Permanently delete this alert?")) return;
    await fetch(`/api/admin/drift-alerts/${id}`, { method: "DELETE" });
    setAlerts((prev) => prev.filter((a) => a.id !== id));
  };

  const criticalCount = alerts.filter((a) => a.severity === "critical").length;

  return (
    <div className="flex flex-col gap-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold text-ink">Drift Alerts</h1>
            {criticalCount > 0 && (
              <span className="badge bg-danger/10 border-danger/20 text-danger">
                {criticalCount} critical
              </span>
            )}
          </div>
          <p className="text-sm text-ink-muted mt-0.5">
            Format degradation and anomaly signals from background reviewers
          </p>
        </div>
        <label className="flex items-center gap-2 text-sm text-ink-muted cursor-pointer select-none hover:text-ink transition-colors">
          <div
            className={`relative w-9 h-5 rounded-full transition-colors ${showResolved ? "bg-brand-600" : "bg-surface-border"}`}
            onClick={() => setShowResolved((v) => !v)}
          >
            <div className={`absolute top-0.5 w-4 h-4 rounded-full bg-white shadow transition-transform ${showResolved ? "translate-x-4" : "translate-x-0.5"}`} />
          </div>
          Show resolved
          <input type="checkbox" className="sr-only" checked={showResolved} onChange={() => {}} />
        </label>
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
          Loading alerts…
        </div>
      ) : alerts.length === 0 ? (
        <div className="card py-16 text-center">
          <p className="text-ink-muted text-sm">No {showResolved ? "resolved" : "open"} alerts.</p>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          {alerts.map((alert, i) => (
            <div
              key={alert.id}
              className="card overflow-hidden animate-fade-up"
              style={{ animationDelay: `${i * 25}ms` }}
            >
              {/* Severity bar */}
              <div className={`h-0.5 w-full ${SEVERITY_BAR[alert.severity]}`} />

              <div className="flex items-start gap-3 px-4 py-3">
                {/* Severity badge */}
                <span className={`badge mt-0.5 capitalize ${SEVERITY_BADGE[alert.severity]}`}>
                  {alert.severity}
                </span>

                {/* Content */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-baseline gap-2">
                    <p className="text-sm font-medium text-ink">{alert.format_name}</p>
                    <span className="text-xs text-ink-faint">
                      {alert.alert_type.replace(/_/g, " ")}
                    </span>
                  </div>
                  {alert.metric_detail && (
                    <p className="text-xs text-ink-muted mt-1 leading-relaxed">{alert.metric_detail}</p>
                  )}
                  {alert.metric_value != null && (
                    <p className="text-xs font-mono text-ink-faint mt-0.5">
                      metric: {alert.metric_value}
                    </p>
                  )}
                </div>

                {/* Date */}
                <span className="text-xs text-ink-faint whitespace-nowrap shrink-0">
                  {fmt(alert.created_at)}
                </span>

                {/* Action */}
                <div className="flex items-center gap-1.5 shrink-0">
                  {!alert.resolved ? (
                    <button
                      onClick={() => resolve(alert.id)}
                      disabled={resolving === alert.id}
                      className="btn-ghost py-1.5 px-3 text-xs whitespace-nowrap disabled:opacity-50"
                    >
                      {resolving === alert.id ? "Resolving…" : "Resolve"}
                    </button>
                  ) : (
                    <span className="badge bg-success/10 border-success/30 text-success whitespace-nowrap">
                      Resolved
                    </span>
                  )}
                  <button
                    onClick={() => handleDelete(alert.id)}
                    className="btn-ghost-danger py-1.5 px-3 text-xs whitespace-nowrap"
                  >
                    Delete
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
