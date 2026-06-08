-- Self-Evolving Agent: Phase 3 schema
-- Adds per-user modeling, drift detection, and auto-synthesis support.

-- 1. Add user_id to skill_experiences (nullable for backward compat)
ALTER TABLE skill_experiences ADD COLUMN IF NOT EXISTS user_id TEXT;
CREATE INDEX IF NOT EXISTS idx_exp_user ON skill_experiences(user_id);

-- 2. User preferences table (Layer 4 — per-user modeling)
CREATE TABLE IF NOT EXISTS user_preferences (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         TEXT NOT NULL UNIQUE,
    display_name    TEXT,
    preferred_formats   TEXT[] DEFAULT '{}',
    correction_style    JSONB DEFAULT '{}',
    session_count       INTEGER DEFAULT 0,
    last_seen_at        TIMESTAMPTZ DEFAULT now(),
    created_at          TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_uprefs_user ON user_preferences(user_id);

-- 3. Drift alerts table — tracks formats whose correction rate is rising
CREATE TABLE IF NOT EXISTS drift_alerts (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    format_name     TEXT NOT NULL,
    alert_type      TEXT NOT NULL CHECK (alert_type IN ('rising_corrections', 'new_format_unhandled', 'skill_decay')),
    severity        TEXT NOT NULL DEFAULT 'info' CHECK (severity IN ('info', 'warning', 'critical')),
    window_start    TIMESTAMPTZ,
    window_end      TIMESTAMPTZ,
    metric_value    FLOAT,
    metric_detail   JSONB DEFAULT '{}',
    resolved        BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT now(),
    resolved_at     TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_drift_format   ON drift_alerts(format_name);
CREATE INDEX IF NOT EXISTS idx_drift_resolved ON drift_alerts(resolved);
CREATE INDEX IF NOT EXISTS idx_drift_created  ON drift_alerts(created_at DESC);

-- 4. Synthesis log — tracks when auto-synthesis produced a skill draft
CREATE TABLE IF NOT EXISTS synthesis_log (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    format_name         TEXT NOT NULL,
    experience_ids      UUID[] NOT NULL,
    cluster_summary     TEXT,
    draft_id            UUID REFERENCES skill_drafts(id),
    created_at          TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_synthesis_format ON synthesis_log(format_name);
