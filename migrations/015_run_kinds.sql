-- Klift schema v15: Klift or the user looked at the kind of this run (ADR 0055). `app/migrate.py` gives the ones from a watch that nobody looked at
-- their kind, once. Adds only (ADR 0004): the previous app version leaves it false, and the next deploy looks at those.
ALTER TABLE runs ADD COLUMN kind_checked boolean NOT NULL DEFAULT false;
