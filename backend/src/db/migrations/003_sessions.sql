-- Session registry: metadata table for frontend-driven session persistence.
-- Enables dashboard recovery after browser restart without losing session list.

CREATE TABLE IF NOT EXISTS sessions (
    thread_id  TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL,
    name       TEXT NOT NULL,
    user_name  TEXT NOT NULL,
    agent_type TEXT NOT NULL,
    phase      TEXT NOT NULL DEFAULT 'idle',
    file_names TEXT[] NOT NULL DEFAULT '{}',
    s3_keys    TEXT[] NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- Required for ON CONFLICT(thread_id) upsert in POST /sessions
CREATE UNIQUE INDEX IF NOT EXISTS idx_sessions_thread_id ON sessions(thread_id);

-- Required for efficient GET /sessions?user_id= queries
CREATE INDEX IF NOT EXISTS idx_sessions_user_created ON sessions(user_id, created_at DESC);
