-- Klift schema v12: the muscles a WOD works (ADR 0048). Adds only (ADR 0004): the previous app version ignores the columns.
-- The keys come from app/muscles.py and are checked by the API, as for exercises. Built-in WODs get theirs on every migrate run.
ALTER TABLE wods
    ADD COLUMN primary_muscles   text[] NOT NULL DEFAULT '{}',
    ADD COLUMN secondary_muscles text[] NOT NULL DEFAULT '{}';

-- A class WOD that is typed in has no row in wods, so its result holds them. Empty for a named WOD.
ALTER TABLE wod_results
    ADD COLUMN primary_muscles   text[] NOT NULL DEFAULT '{}',
    ADD COLUMN secondary_muscles text[] NOT NULL DEFAULT '{}';
