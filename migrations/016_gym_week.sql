-- Klift schema v16: a gym day repeats every week, with its own routine (ADR 0056). Adds only (ADR 0004): the previous app version
-- ignores the table and the column.

-- Which days are gym days stays in training_profiles.gym_days: installed apps read and write it. A row here says what is done on one of
-- them. A row for a day that is no gym day any more counts for nothing, and is there again when the day comes back.
CREATE TABLE gym_days (
    user_id     text        NOT NULL,
    weekday     smallint    NOT NULL CHECK (weekday BETWEEN 1 AND 7),       -- 1 = Monday
    routine_id  uuid        REFERENCES routines (id) ON DELETE SET NULL,
    source      text        NOT NULL DEFAULT 'self' CHECK (source IN ('self', 'klift')),   -- who chose the routine
    starts_on   date        NOT NULL,                                       -- since when: Klift's routines are for four weeks
    updated_at  timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, weekday)
);
CREATE INDEX gym_days_routine ON gym_days (routine_id) WHERE routine_id IS NOT NULL;
CREATE POLICY own ON gym_days USING (user_id = (SELECT current_setting('app.user_id', true)));
ALTER TABLE gym_days ENABLE ROW LEVEL SECURITY;

-- The day of the weekly plan that this row takes the place of: changed, moved to another date, skipped or done. NULL for anything else.
ALTER TABLE planned_workouts ADD COLUMN weekly_on date CHECK (weekly_on IS NULL OR kind IN ('gym', 'crossfit'));
CREATE UNIQUE INDEX planned_workouts_weekly ON planned_workouts (user_id, kind, weekly_on) WHERE weekly_on IS NOT NULL;
