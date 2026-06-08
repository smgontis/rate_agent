-- Add applied_at column to skill_drafts for tracking background application
ALTER TABLE skill_drafts ADD COLUMN IF NOT EXISTS applied_at TIMESTAMPTZ;
