import Link from "next/link";

const NAV_ITEMS = [
  { href: "/admin/skill-drafts",    label: "Skill Drafts" },
  { href: "/admin/drift-alerts",    label: "Drift Alerts" },
  { href: "/admin/synthesis-log",   label: "Synthesis Log" },
  { href: "/admin/skill-experiences", label: "Experiences" },
];

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex flex-col min-h-screen bg-surface-sunken">
      <header className="bg-white border-b border-surface-border px-6 py-3 flex items-center gap-4">
        <Link href="/dashboard" className="btn-ghost text-xs gap-1.5">
          <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M10 19l-7-7m0 0l7-7m-7 7h18" />
          </svg>
          Back
        </Link>
        <div className="h-4 w-px bg-surface-border" />
        <span className="text-xs font-semibold text-ink-muted uppercase tracking-wider">Admin</span>
        <nav className="flex items-center gap-1 ml-2">
          {NAV_ITEMS.map(({ href, label }) => (
            <Link
              key={href}
              href={href}
              className="px-3 py-1.5 text-sm rounded-lg text-ink-muted hover:bg-surface-sunken hover:text-ink transition-colors"
            >
              {label}
            </Link>
          ))}
        </nav>
      </header>
      <main className="flex-1 p-6 max-w-5xl mx-auto w-full">
        {children}
      </main>
    </div>
  );
}
