-- Klift schema v8: a pace for planned runs and their steps (ADR 0035). Adds only (ADR 0004): the previous app version ignores it.
-- Seconds per kilometre. Both or neither, and the fast end is the smaller number.
ALTER TABLE planned_workouts
    ADD COLUMN pace_fast_s smallint CHECK (pace_fast_s BETWEEN 120 AND 1200),
    ADD COLUMN pace_slow_s smallint CHECK (pace_slow_s BETWEEN 120 AND 1200),
    ADD CONSTRAINT planned_workouts_pace CHECK (num_nonnulls(pace_fast_s, pace_slow_s) IN (0, 2) AND pace_fast_s <= pace_slow_s
                                                AND (kind = 'run' OR pace_fast_s IS NULL));
ALTER TABLE planned_run_steps
    ADD COLUMN pace_fast_s smallint CHECK (pace_fast_s BETWEEN 120 AND 1200),
    ADD COLUMN pace_slow_s smallint CHECK (pace_slow_s BETWEEN 120 AND 1200),
    ADD CONSTRAINT planned_run_steps_pace CHECK (num_nonnulls(pace_fast_s, pace_slow_s) IN (0, 2) AND pace_fast_s <= pace_slow_s);
