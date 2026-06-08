-- Self-Evolving Agent: Phase 1 schema
-- Adds skill_experiences (learning signal) and skill_drafts (pending improvements)
-- to the same Aurora PostgreSQL database used by LangGraph checkpointer.

CREATE TABLE IF NOT EXISTS skill_experiences (
    id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    thread_id            TEXT NOT NULL,
    format_guess         TEXT,
    doc_fingerprint      TEXT,
    corrections          JSONB DEFAULT '{}',
    outcome              TEXT NOT NULL CHECK (outcome IN ('accepted', 'corrected', 'rejected')),
    multi_criteria_score JSONB DEFAULT '{}',
    tool_call_count      INTEGER DEFAULT 0,
    created_at           TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_exp_format   ON skill_experiences(format_guess);
CREATE INDEX IF NOT EXISTS idx_exp_outcome  ON skill_experiences(outcome);
CREATE INDEX IF NOT EXISTS idx_exp_created  ON skill_experiences(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_exp_thread   ON skill_experiences(thread_id);

CREATE TABLE IF NOT EXISTS skill_drafts (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    skill_name            TEXT NOT NULL,
    action                TEXT NOT NULL DEFAULT 'patch' CHECK (action IN ('patch', 'create', 'delete')),
    patch_old             TEXT,
    patch_new             TEXT,
    full_content          TEXT,
    trigger_patterns      TEXT[],
    rationale             TEXT,
    source_thread_id      TEXT,
    source_experience_ids UUID[],
    status                TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    reviewer_notes        TEXT,
    created_at            TIMESTAMPTZ DEFAULT now(),
    reviewed_at           TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_drafts_status  ON skill_drafts(status);
CREATE INDEX IF NOT EXISTS idx_drafts_skill   ON skill_drafts(skill_name);
CREATE INDEX IF NOT EXISTS idx_drafts_created ON skill_drafts(created_at DESC);
