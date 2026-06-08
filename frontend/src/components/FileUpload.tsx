"use client";

import { useCallback, useRef, useState } from "react";

type UploadState =
  | { status: "idle" }
  | { status: "uploading"; filename: string; progress: number }
  | { status: "done"; filename: string }
  | { status: "error"; message: string };

const ACCEPTED_TYPES = [
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  "application/vnd.ms-excel",
];
const ACCEPTED_EXTENSIONS = ".pdf,.xlsx,.xls";

interface Props {
  sessionId: string;
  onUploadComplete?: () => void;
}

export function FileUpload({ sessionId, onUploadComplete }: Props) {
  const [uploadState, setUploadState] = useState<UploadState>({ status: "idle" });
  const [toast, setToast] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const threadId = sessionId;

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 4000);
  };

  const handleFile = useCallback(
    async (file: File) => {
      if (uploadState.status === "done" || uploadState.status === "uploading") {
        showToast("This session already has an active document. Complete or reset the current session before uploading a new file.");
        return;
      }

      if (!ACCEPTED_TYPES.includes(file.type)) {
        showToast("Only PDF, XLSX, and XLS files are accepted.");
        return;
      }

      setUploadState({ status: "uploading", filename: file.name, progress: 0 });

      try {
        // 1. Request presigned PUT URL from backend
        const urlRes = await fetch("/api/upload-url", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ filename: file.name, contentType: file.type, threadId }),
        });

        if (!urlRes.ok) {
          const { error } = await urlRes.json();
          throw new Error(error || "Failed to get upload URL");
        }

        const { presignedPutUrl, s3Key } = await urlRes.json();

        setUploadState({ status: "uploading", filename: file.name, progress: 30 });

        // 2. PUT directly to S3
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
          throw new Error(`Upload failed (${putRes.status})${detail}`);
        }

        setUploadState({ status: "uploading", filename: file.name, progress: 80 });

        // 3. Notify backend upload is complete
        const completeRes = await fetch("/api/upload-complete", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ s3Keys: [s3Key], threadId: threadId ?? "" }),
        });

        if (!completeRes.ok) {
          const { error } = await completeRes.json();
          throw new Error(error || "Upload notification failed");
        }

        setUploadState({ status: "done", filename: file.name });
        onUploadComplete?.();
      } catch (err) {
        const message = err instanceof Error ? err.message : "Upload failed. Please try again.";
        setUploadState({ status: "error", message });
      }
    },
    [uploadState.status, threadId]
  );

  const onInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
    // Reset so the same file can be re-selected after an error
    e.target.value = "";
  };

  const onDragOver = (e: React.DragEvent) => {
    e.preventDefault();
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    if (uploadState.status === "done" || uploadState.status === "uploading") {
      showToast("This session already has an active document. Complete or reset the current session before uploading a new file.");
      return;
    }
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  };

  const isDisabled =
    uploadState.status === "done" || uploadState.status === "uploading";

  return (
    <div className="flex flex-col gap-2">
      {/* Toast */}
      {toast && (
        <div className="text-xs text-warning bg-warning/10 border border-warning/30 rounded px-3 py-2">
          {toast}
        </div>
      )}

      {/* Drop zone */}
      <div
        onDragOver={onDragOver}
        onDrop={onDrop}
        onClick={() => !isDisabled && inputRef.current?.click()}
        className={`
          border-2 border-dashed rounded-lg p-6 text-center cursor-pointer transition-colors
          ${isDisabled
            ? "border-surface-border bg-surface-raised cursor-not-allowed"
            : "border-surface-border hover:border-brand-400 hover:bg-brand-50"}
        `}
      >
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED_EXTENSIONS}
          className="hidden"
          disabled={isDisabled}
          onChange={onInputChange}
        />

        {uploadState.status === "idle" && (
          <>
            <p className="text-sm text-ink-muted font-medium">
              Drop a file here or click to upload
            </p>
            <p className="text-xs text-ink-faint mt-1">PDF, XLSX, or XLS</p>
          </>
        )}

        {uploadState.status === "uploading" && (
          <div className="flex flex-col gap-2">
            <p className="text-sm text-brand-700 font-medium truncate">
              Uploading {uploadState.filename}…
            </p>
            <div className="w-full bg-brand-100 rounded-full h-1.5">
              <div
                className="bg-brand-500 h-1.5 rounded-full transition-all"
                style={{ width: `${uploadState.progress}%` }}
              />
            </div>
          </div>
        )}

        {uploadState.status === "done" && (
          <p className="text-sm text-success font-medium truncate">
            Processing {uploadState.filename}…
          </p>
        )}

        {uploadState.status === "error" && (
          <p className="text-sm text-danger">
            {uploadState.message}
          </p>
        )}
      </div>

      {/* Re-enable button after error */}
      {uploadState.status === "error" && (
        <button
          className="text-xs text-brand-600 hover:underline self-start"
          onClick={() => setUploadState({ status: "idle" })}
        >
          Try again
        </button>
      )}
    </div>
  );
}
