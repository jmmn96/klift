-- Klift schema v13: exercises that are counted in seconds, such as the plank (ADR 0052). The seconds are in `reps` of lift_sets and
-- routine_sets: one number per set, whatever it counts. Adds only (ADR 0004): the previous app version shows them as reps.
ALTER TABLE exercises ADD COLUMN timed boolean NOT NULL DEFAULT false;
