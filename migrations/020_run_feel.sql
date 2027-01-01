-- Klift schema v20: how a run felt (ADR 0074). 1 = very weak, 3 = normal, 5 = very strong. NULL = not said.
ALTER TABLE runs ADD COLUMN feel smallint CHECK (feel BETWEEN 1 AND 5);
