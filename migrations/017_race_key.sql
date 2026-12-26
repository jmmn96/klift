-- Klift schema v17: which race of the race lists a run was (ADR 0057), a key of EVENTS in `app/races.py`. Empty = none.
-- Adds only (ADR 0004): the previous app version leaves it empty. The runs table has its row-level security already.
ALTER TABLE runs ADD COLUMN race_key text NOT NULL DEFAULT '' CHECK (length(race_key) <= 60);
