-- Klift schema v19: stretching: one goal, what was measured for it, and sessions as activities (ADR 0068).
-- not only adding: the CHECKs on activities.kind and planned_workouts.weekly_on are dropped and added again in this transaction. Both only allow more than before.

-- One goal at a time. The API checks which goals there are, not the database: a new goal needs no migration.
CREATE TABLE stretch_plans (
    user_id    text        PRIMARY KEY,
    goal       text        NOT NULL CHECK (length(goal) BETWEEN 1 AND 40),
    days       smallint[]  NOT NULL CHECK (cardinality(days) BETWEEN 1 AND 7 AND days <@ '{1,2,3,4,5,6,7}'),   -- 1 = Monday
    started_on date        NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE POLICY own ON stretch_plans USING (user_id = (SELECT current_setting('app.user_id', true)));
ALTER TABLE stretch_plans ENABLE ROW LEVEL SECURITY;

-- How many cm there are still to go, one row for a goal and a day. The front split has a side each, the other goals one number.
-- They stay when the plan is deleted.
CREATE TABLE stretch_checks (
    user_id     text         NOT NULL,
    goal        text         NOT NULL CHECK (length(goal) BETWEEN 1 AND 40),
    measured_on date         NOT NULL,
    cm          numeric(4,1) CHECK (cm BETWEEN 0 AND 150),
    left_cm     numeric(4,1) CHECK (left_cm BETWEEN 0 AND 150),
    right_cm    numeric(4,1) CHECK (right_cm BETWEEN 0 AND 150),
    created_at  timestamptz  NOT NULL DEFAULT now(),
    CHECK (num_nonnulls(cm, left_cm, right_cm) >= 1),
    PRIMARY KEY (user_id, goal, measured_on)
);
CREATE POLICY own ON stretch_checks USING (user_id = (SELECT current_setting('app.user_id', true)));
ALTER TABLE stretch_checks ENABLE ROW LEVEL SECURITY;

-- A stretching session is an activity. What was done in it: goal, stage, seconds of a hold and how it felt (schemas.StretchDone).
ALTER TABLE activities DROP CONSTRAINT activities_kind_check;
ALTER TABLE activities ADD CONSTRAINT activities_kind_check
    CHECK (kind IN ('hyrox', 'pilates', 'yoga', 'cycling', 'swimming', 'other', 'stretching'));
ALTER TABLE activities ADD COLUMN stretch jsonb CHECK (stretch IS NULL OR (kind = 'stretching' AND jsonb_typeof(stretch) = 'object'));

-- A stretching day repeats every week too. It is planned as kind 'other'.
ALTER TABLE planned_workouts DROP CONSTRAINT planned_workouts_check2;   -- the one of 016 on weekly_on
ALTER TABLE planned_workouts ADD CONSTRAINT planned_workouts_weekly_on_check
    CHECK (weekly_on IS NULL OR kind IN ('gym', 'crossfit', 'other'));
