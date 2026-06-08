"use client";

import { useCallback, useRef, useState } from "react";
import { createSession, updateSession, type RateSession } from "@/lib/sessions";
import type { AuthUser } from "@/lib/auth";

const AGENT_TYPES = [
  { id: "rate_extraction_agent", label: "Rate Extraction Agent", description: "Extracts rate tables from PDF and Excel documents into LifePRO format" },
];

const ACCEPTED_TYPES = [
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  "application/vnd.ms-excel",
];

type Step = "configure" | "upload" | "processing";

interface Props {
  user: AuthUser;
  onClose: () => void;
  onCreated: (session: RateSession) => void;
}

export function NewSessionModal({ user, onClose, onCreated }: Props) {
  const [step, setStep] = useState<Step>("configure");
  const [sessionName, setSessionName] = useState("");
  const [agentType, setAgentType] = useState(AGENT_TYPES[0].id);
  const [configError, setConfigError] = useState<string | null>(null);

  const [session, setSession] = useState<RateSession | null>(null);
  const [files, setFiles] = useState<File[]>([]);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // ── Step 1: Configure ──────────────────────────────────────────────────────
  const handleConfigure = () => {
    if (!sessionName.trim()) {
      setConfigError("Session name is required.");
      return;
    }
    const s = createSession(sessionName.trim(), agentType, user.id, user.name);
    setSession(s);
    setStep("upload");
  };

  // ── Step 2: Upload ─────────────────────────────────────────────────────────
  const handleFileDrop = useCallback((incoming: FileList | null) => {
    if (!incoming) return;
    const valid = Array.from(incoming).filter((f) => ACCEPTED_TYPES.includes(f.type));
    if (valid.length === 0) {
      setUploadError("Only PDF, XLSX, or XLS files are accepted.");
      return;
    }
    setUploadError(null);
    setFiles((prev) => {
      const dedupedValid = valid.filter((f) => !prev.some((p) => p.name === f.name));
      return [...prev, ...dedupedValid];
    });
  }, []);

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    handleFileDrop(e.dataTransfer.files);
  };

  const removeFile = (name: string) => setFiles((prev) => prev.filter((f) => f.name !== name));

  const handleUpload = async () => {
    if (!session || files.length === 0) {
      setUploadError("Add at least one file before continuing.");
      return;
    }
    setUploadError(null);
    setStep("processing");
    setUploadProgress(0);

    const s3Keys: string[] = [];
    const fileNames: string[] = files.map((f) => f.name);

    try {
      // Phase 1: upload all files to S3, collect their keys
      for (let i = 0; i < files.length; i++) {
        const file = files[i];

        const urlRes = await fetch("/api/upload-url", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ filename: file.name, contentType: file.type, threadId: session.id }),
        });
        if (!urlRes.ok) {
          const errBody = urlRes.headers.get("content-type")?.includes("application/json")
            ? (await urlRes.json()).error
            : await urlRes.text();
          throw new Error(errBody || "URL error");
        }
        const { presignedPutUrl, s3Key } = await urlRes.json();

        const putRes = await fetch(presignedPutUrl, {
          method: "PUT",
          headers: { "Content-Type": file.type },
          body: file,
        });
        if (!putRes.ok) throw new Error(`Upload failed (${putRes.status})`);

        s3Keys.push(s3Key);
        setUploadProgress(Math.round(((i + 1) / files.length) * 80));
      }

      // Phase 2: notify backend once with all keys so agent is bootstrapped once
      const completeRes = await fetch("/api/upload-complete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ s3Keys, threadId: session.id }),
      });
      if (!completeRes.ok) {
        const errBody = completeRes.headers.get("content-type")?.includes("application/json")
          ? (await completeRes.json()).error
          : await completeRes.text();
        throw new Error(errBody || "Notify failed");
      }
      setUploadProgress(100);

      updateSession(session.id, { phase: "ready", s3Keys, fileNames });
      onCreated({ ...session, phase: "ready", s3Keys, fileNames });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Upload failed";
      updateSession(session.id, { phase: "error", error: msg });
      setUploadError(msg);
      setStep("upload");
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 animate-fade-in"
      onClick={(e) => e.target === e.currentTarget && onClose()}
    >
      <div className="w-full max-w-lg card animate-fade-up overflow-hidden">
        {/* Modal header */}
        <div className="px-6 pt-5 pb-4 border-b border-surface-border">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-medium text-ink" style={{ letterSpacing: "-0.01em" }}>New extraction session</h2>
            <button onClick={onClose} className="btn-ghost p-1.5">
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          {/* Step bar */}
          {(() => {
            const steps: { id: Step; label: string }[] = [
              { id: "configure", label: "Configure" },
              { id: "upload",    label: "Upload" },
              { id: "processing", label: "Processing" },
            ];
            const currentIdx = steps.findIndex((s) => s.id === step);
            return (
              <div className="flex items-center">
                {steps.map((s, i) => {
                  const done    = i < currentIdx;
                  const active  = i === currentIdx;
                  return (
                    <div key={s.id} className="flex items-center flex-1 last:flex-none">
                      <div className="flex flex-col items-center gap-1">
                        <div className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold border-2 transition-all ${
                          done   ? "bg-success border-success text-white" :
                          active ? "bg-brand-600 border-brand-600 text-white" :
                                   "border-surface-border text-ink-faint bg-white"
                        }`}>
                          {done ? (
                            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                              <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                            </svg>
                          ) : i + 1}
                        </div>
                        <span className={`text-xs font-medium ${active ? "text-brand-600" : done ? "text-success" : "text-ink-faint"}`}>
                          {s.label}
                        </span>
                      </div>
                      {i < steps.length - 1 && (
                        <div className={`flex-1 h-0.5 mx-2 mb-4 rounded-full transition-all ${done ? "bg-success" : "bg-surface-border"}`} />
                      )}
                    </div>
                  );
                })}
              </div>
            );
          })()}
        </div>

        {/* Step: Configure */}
        {step === "configure" && (
          <div className="px-6 py-5 flex flex-col gap-5">
            <div className="flex flex-col gap-1.5">
              <label htmlFor="sname" className="text-sm font-medium text-ink">Session name</label>
              <input
                id="sname"
                type="text"
                className="input"
                placeholder="e.g. PathPRO Q2 2025 Rates"
                value={sessionName}
                onChange={(e) => { setSessionName(e.target.value); setConfigError(null); }}
                onKeyDown={(e) => e.key === "Enter" && handleConfigure()}
                autoFocus
              />
            </div>

            <div className="flex flex-col gap-2">
              <label className="text-sm font-medium text-ink">Agent type</label>
              {AGENT_TYPES.map((a) => (
                <label
                  key={a.id}
                  className={`flex items-start gap-3 p-3 rounded-lg border cursor-pointer transition-all ${agentType === a.id ? "border-brand-500 bg-brand-50" : "border-surface-border hover:border-brand-200"}`}
                >
                  <input
                    type="radio"
                    name="agentType"
                    value={a.id}
                    checked={agentType === a.id}
                    onChange={() => setAgentType(a.id)}
                    className="mt-0.5 accent-brand-600"
                  />
                  <div>
                    <p className="text-sm font-medium text-ink">{a.label}</p>
                    <p className="text-xs text-ink-muted mt-0.5">{a.description}</p>
                  </div>
                </label>
              ))}
            </div>

            {configError && (
              <p className="text-sm text-danger">{configError}</p>
            )}

            <div className="flex justify-end gap-2 pt-1">
              <button onClick={onClose} className="btn-ghost">Cancel</button>
              <button onClick={handleConfigure} className="btn-primary">Continue →</button>
            </div>
          </div>
        )}

        {/* Step: Upload */}
        {step === "upload" && (
          <div className="px-6 py-5 flex flex-col gap-4">
            <p className="text-sm text-ink-muted">
              Add the PDF or Excel rate card files for <span className="font-medium text-ink">{session?.name}</span>.
            </p>

            {/* Drop zone */}
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={onDrop}
              onClick={() => inputRef.current?.click()}
              className="border-2 border-dashed border-surface-border rounded-xl p-8 text-center cursor-pointer hover:border-brand-400 hover:bg-brand-50/50 transition-all"
            >
              <input
                ref={inputRef}
                type="file"
                accept=".pdf,.xlsx,.xls"
                multiple
                data-testid="file-upload-input"
                className="hidden"
                onChange={(e) => { handleFileDrop(e.target.files); e.target.value = ""; }}
              />
              <svg className="w-8 h-8 text-ink-faint mx-auto mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
              </svg>
              <p className="text-sm font-medium text-ink">Drop files here or click to browse</p>
              <p className="text-xs text-ink-faint mt-1">PDF, XLSX, XLS</p>
            </div>

            {/* File list */}
            {files.length > 0 && (
              <ul className="flex flex-col gap-1.5">
                {files.map((f) => (
                  <li key={f.name} className="flex items-center gap-2 px-3 py-2 bg-surface-sunken rounded-lg text-sm">
                    <svg className="w-4 h-4 text-brand-500 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                    <span className="flex-1 truncate text-ink font-medium">{f.name}</span>
                    <span className="text-ink-faint text-xs">{(f.size / 1024).toFixed(0)} KB</span>
                    <button onClick={() => removeFile(f.name)} className="text-ink-faint hover:text-danger transition-colors">
                      <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                      </svg>
                    </button>
                  </li>
                ))}
              </ul>
            )}

            {uploadError && (
              <p className="text-sm text-danger">{uploadError}</p>
            )}

            <div className="flex justify-between gap-2 pt-1">
              <button onClick={() => setStep("configure")} className="btn-ghost">← Back</button>
              <button
                onClick={handleUpload}
                disabled={files.length === 0}
                className="btn-primary disabled:opacity-50"
              >
                Upload & start →
              </button>
            </div>
          </div>
        )}

        {/* Step: Processing */}
        {step === "processing" && (
          <div className="px-6 py-10 flex flex-col items-center gap-4 text-center">
            <div className="w-12 h-12 rounded-full bg-brand-50 border border-brand-200 flex items-center justify-center">
              <svg className="w-6 h-6 text-brand-600 animate-spin" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
            </div>
            <div>
              <p className="font-semibold text-ink">Uploading files…</p>
              <p className="text-sm text-ink-muted mt-1">Preparing documents for the agent</p>
            </div>
            <div className="w-48 bg-surface-sunken rounded-full h-1.5 overflow-hidden">
              <div
                className="bg-brand-600 h-1.5 rounded-full transition-all duration-300"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
            <p className="text-xs text-ink-faint font-mono">{uploadProgress}%</p>
          </div>
        )}
      </div>
    </div>
  );
}
