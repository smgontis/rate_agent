import {
  EXL_MIDNIGHT,
  EXL_ORANGE,
  EXL_LIGHT_BLUE,
  EXL_MIDNIGHT_40,
  EXL_LETTER_SPACING,
} from "@/lib/exl-brand";

export function AuthBrandPanel() {
  const FEATURES = [
    { icon: "M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z", label: "PDF & Excel ingestion", desc: "Automatically parses rate card tables from any format" },
    { icon: "M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4", label: "Human-in-loop review", desc: "Confirm the extraction plan before committing data" },
    { icon: "M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4", label: "LifePRO CSV export", desc: "One-click download in the exact upload format required" },
  ];

  return (
    <div
      className="hidden md:flex flex-col justify-between p-10 relative overflow-hidden"
      style={{ backgroundColor: EXL_MIDNIGHT }}
    >
      {/* Subtle dot-grid texture */}
      <div
        aria-hidden
        className="absolute inset-0 opacity-[0.06]"
        style={{
          backgroundImage: "radial-gradient(circle, #fff 1px, transparent 1px)",
          backgroundSize: "24px 24px",
        }}
      />

      {/* EXL Forward Progress Arrow — brand compositional device */}
      <div
        aria-hidden
        className="absolute -bottom-16 -right-16 opacity-[0.08]"
        style={{
          width: 0,
          height: 0,
          borderTop: "220px solid transparent",
          borderBottom: "220px solid transparent",
          borderLeft: `380px solid ${EXL_ORANGE}`,
        }}
      />

      {/* Brand mark */}
      <div className="relative z-10 w-full">
        <div className="flex items-center gap-3 mb-10">
          <div
            className="w-9 h-9 flex items-center justify-center"
            style={{ backgroundColor: EXL_ORANGE, borderRadius: "4px" }}
          >
            <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          </div>
          <div className="flex flex-col">
            <span className="text-white font-bold uppercase leading-none" style={{ fontSize: "9px", letterSpacing: "0.08em" }}>
              EXL Service
            </span>
            <span className="text-white font-medium text-sm leading-tight" style={{ letterSpacing: EXL_LETTER_SPACING }}>
              Rate Extraction Agent
            </span>
          </div>
        </div>

        <h2
          className="text-white leading-tight mb-3"
          style={{ fontSize: "clamp(28px, 3vw, 40px)", fontWeight: 300, letterSpacing: EXL_LETTER_SPACING, lineHeight: 1.1 }}
        >
          Extract insurance<br />rates in minutes,<br />not hours.
        </h2>
        <p className="text-sm leading-relaxed" style={{ color: EXL_LIGHT_BLUE, fontWeight: 300, letterSpacing: EXL_LETTER_SPACING }}>
          AI-powered extraction from any PDF or Excel rate card — reviewed by you, exported to LifePRO format automatically.
        </p>
      </div>

      {/* Feature list */}
      <ul className="relative z-10 flex flex-col gap-5">
        {FEATURES.map((f) => (
          <li key={f.label} className="flex items-start gap-3">
            <div
              className="w-7 h-7 flex items-center justify-center shrink-0 mt-0.5"
              style={{
                backgroundColor: "rgba(251, 78, 11, 0.15)",
                border: `1px solid rgba(251, 78, 11, 0.3)`,
                borderRadius: "4px",
              }}
            >
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke={EXL_ORANGE} strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d={f.icon} />
              </svg>
            </div>
            <div>
              <p className="text-white text-sm font-medium leading-snug" style={{ letterSpacing: EXL_LETTER_SPACING }}>{f.label}</p>
              <p className="text-xs mt-0.5 leading-snug" style={{ color: EXL_LIGHT_BLUE, letterSpacing: EXL_LETTER_SPACING, fontWeight: 300 }}>{f.desc}</p>
            </div>
          </li>
        ))}
      </ul>

      {/* Footer note */}
      <p className="relative z-10 text-xs mt-8" style={{ color: EXL_MIDNIGHT_40, letterSpacing: EXL_LETTER_SPACING }}>
        Powered by Claude on AWS Bedrock · EXL Service
      </p>
    </div>
  );
}
