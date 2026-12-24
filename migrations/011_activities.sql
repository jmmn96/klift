-- Klift schema v11: training that is not lifting, a WOD or a run, such as Pilates (ADR 0046). Adds only (ADR 0004): the previous app
-- version ignores the table and the column.
CREATE TABLE activities (
    id           uuid         PRIMARY KEY,   -- made by the app: sending the same one twice stores it once
    user_id      text         NOT NULL,
    performed_on date         NOT NULL,
    kind         text         NOT NULL CHECK (kind IN ('hyrox', 'pilates', 'yoga', 'cycling', 'swimming', 'other')),
    title        text         NOT NULL DEFAULT '' CHECK (length(title) <= 120),
    duration_s   integer      CHECK (duration_s BETWEEN 1 AND 259200),
    rpe          numeric(3,1) CHECK (rpe BETWEEN 1 AND 10),
    notes        text         NOT NULL DEFAULT '' CHECK (length(notes) <= 2000),
    created_at   timestamptz  NOT NULL DEFAULT now(),
    updated_at   timestamptz  NOT NULL DEFAULT now(),
    CHECK (kind <> 'other' OR title <> '')   -- something else needs a name
);
CREATE INDEX activities_user_date ON activities (user_id, performed_on DESC);
CREATE POLICY own ON activities USING (user_id = (SELECT current_setting('app.user_id', true)));
ALTER TABLE activities ENABLE ROW LEVEL SECURITY;

-- What someone does on which day of the week, besides gym_days and crossfit_days. Those two stay: installed apps read and write them.
ALTER TABLE training_profiles ADD COLUMN other_days jsonb NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(other_days) = 'array');
