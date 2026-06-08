"use client";

import { useState, FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { signUp } from "@/lib/auth";
import { AuthBrandPanel } from "@/components/AuthBrandPanel";

export default function SignupPage() {
  const router = useRouter();
  const [name, setName]         = useState("");
  const [email, setEmail]       = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm]   = useState("");
  const [error, setError]       = useState<string | null>(null);
  const [loading, setLoading]   = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!name || !email || !password) { setError("All fields are required."); return; }
    if (password !== confirm)         { setError("Passwords do not match."); return; }
    if (password.length < 8)          { setError("Password must be at least 8 characters."); return; }
    setLoading(true);
    try {
      signUp(name, email, password);
      router.push("/dashboard");
    } catch {
      setError("Could not create account. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen grid md:grid-cols-[2fr_3fr] bg-white">
      {/* ── Left: brand panel ─────────────────────────────────────── */}
      <AuthBrandPanel />

      {/* ── Right: form ───────────────────────────────────────────── */}
      <div className="flex flex-col items-center justify-center px-6 py-12 bg-surface-sunken">
        <div className="w-full animate-fade-up" style={{ maxWidth: "384px" }}>

          {/* Mobile-only brand mark */}
          <div className="flex items-center gap-2.5 mb-8 md:hidden">
            <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
              <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            </div>
            <span className="font-semibold text-ink text-sm">Rate Extraction Agent</span>
          </div>

          <div className="mb-7">
            <h1 className="text-2xl font-light text-ink" style={{ letterSpacing: "-0.01em" }}>Create account</h1>
            <p className="text-sm text-ink-muted mt-1" style={{ fontWeight: 300 }}>Set up your account to start extracting rates.</p>
          </div>

          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            {error && (
              <div className="rounded-lg bg-danger/10 border border-danger/20 px-3 py-2.5 text-sm text-danger">
                {error}
              </div>
            )}

            <div className="flex flex-col gap-1.5">
              <label htmlFor="name" className="text-sm font-medium text-ink">Full name</label>
              <input
                id="name" type="text" autoComplete="name" className="input"
                placeholder="Jane Smith"
                value={name} onChange={(e) => setName(e.target.value)}
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="email" className="text-sm font-medium text-ink">Email address</label>
              <input
                id="email" type="email" autoComplete="email" className="input"
                placeholder="you@example.com"
                value={email} onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div className="flex flex-col gap-4">
              <div className="flex flex-col gap-1.5">
                <label htmlFor="password" className="text-sm font-medium text-ink">Password</label>
                <input
                  id="password" type="password" autoComplete="new-password" className="input"
                  placeholder="Min. 8 chars"
                  value={password} onChange={(e) => setPassword(e.target.value)}
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <label htmlFor="confirm" className="text-sm font-medium text-ink">Confirm password</label>
                <input
                  id="confirm" type="password" autoComplete="new-password" className="input"
                  placeholder="••••••••"
                  value={confirm} onChange={(e) => setConfirm(e.target.value)}
                />
              </div>
            </div>

            <button type="submit" disabled={loading} className="btn-primary w-full mt-1 py-2.5">
              {loading ? "Creating account…" : "Create account"}
            </button>
          </form>

          <p className="text-center text-sm text-ink-muted mt-6">
            Already have an account?{" "}
            <Link href="/login" className="text-brand-600 font-semibold hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
