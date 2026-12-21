-- Klift schema v2: target muscles per exercise, and per-user settings (ADR 0014).
-- Adds only (ADR 0004): the previous app version ignores the new columns and table.

-- Muscle keys come from app/muscles.py and are checked by the API, not here, so a new
-- muscle group needs no migration.
ALTER TABLE exercises
    ADD COLUMN primary_muscles   text[] NOT NULL DEFAULT '{}',
    ADD COLUMN secondary_muscles text[] NOT NULL DEFAULT '{}';

CREATE TABLE user_settings (
    user_id     text        PRIMARY KEY,
    body_type   text        CHECK (body_type IN ('male','female')),   -- NULL = not chosen yet
    updated_at  timestamptz NOT NULL DEFAULT now()
);
