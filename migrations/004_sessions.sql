-- Klift schema v4: training sessions (ADR 0016). Adds only (ADR 0004): the previous app version
-- ignores the new table and columns. Existing rows get their sessions from the repair step that
-- app/migrate.py runs after the SQL files, on every run.
CREATE TABLE sessions (
    id           uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      text        NOT NULL,
    performed_on date        NOT NULL,
    title        text        NOT NULL DEFAULT '' CHECK (length(title) <= 120),
    notes        text        NOT NULL DEFAULT '' CHECK (length(notes) <= 2000),
    started_at   timestamptz,
    ended_at     timestamptz CHECK (ended_at IS NULL OR started_at IS NULL OR ended_at >= started_at),
    import_id    uuid,                                   -- set when a CSV import made it (ADR 0015)
    created_at   timestamptz NOT NULL DEFAULT now(),
    updated_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX sessions_user_date ON sessions (user_id, performed_on DESC, created_at);

-- NULL only for rows the previous app version writes during a deploy; the repair attaches them.
ALTER TABLE lift_entries ADD COLUMN session_id uuid REFERENCES sessions (id) ON DELETE CASCADE;
ALTER TABLE wod_results  ADD COLUMN session_id uuid REFERENCES sessions (id) ON DELETE CASCADE;
CREATE INDEX lift_entries_session ON lift_entries (session_id);
CREATE INDEX wod_results_session  ON wod_results (session_id);
