-- Klift schema v13: a name for a run, such as the race it was (ADR 0053). Adds only (ADR 0004): the previous app version ignores it.
ALTER TABLE runs ADD COLUMN title text NOT NULL DEFAULT '' CHECK (length(title) <= 120);
