-- Klift schema v7: runs, a schedule and a training profile (ADR 0033). Adds only (ADR 0004): the
-- previous app version ignores the new tables.

-- A run stands on its own: it is not part of a gym session (ADR 0016 is about lifts and WODs).
CREATE TABLE runs (
    id           uuid         PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      text         NOT NULL,
    performed_on date         NOT NULL,
    started_at   timestamptz,
    distance_m   integer      NOT NULL CHECK (distance_m BETWEEN 1 AND 500000),
    duration_s   integer      NOT NULL CHECK (duration_s BETWEEN 1 AND 259200),
    kind         text         NOT NULL DEFAULT 'easy'
                 CHECK (kind IN ('easy', 'long', 'tempo', 'intervals', 'race', 'other')),
    ascent_m     integer      CHECK (ascent_m BETWEEN 0 AND 20000),
    avg_hr       smallint     CHECK (avg_hr BETWEEN 30 AND 250),
    rpe          numeric(3,1) CHECK (rpe BETWEEN 1 AND 10),
    notes        text         NOT NULL DEFAULT '' CHECK (length(notes) <= 2000),
    source       text         NOT NULL DEFAULT 'manual' CHECK (source IN ('manual', 'health', 'garmin')),
    external_id  text         CHECK (length(external_id) BETWEEN 1 AND 200),  -- the watch's id for it
    created_at   timestamptz  NOT NULL DEFAULT now(),
    updated_at   timestamptz  NOT NULL DEFAULT now(),
    CHECK ((source = 'manual') = (external_id IS NULL))
);
CREATE INDEX runs_user_date ON runs (user_id, performed_on DESC);
-- The same run can come in many times; it is stored once.
CREATE UNIQUE INDEX runs_external ON runs (user_id, source, external_id) WHERE external_id IS NOT NULL;

-- The schedule: what someone means to do on a day. Never training (ADR 0021): nothing here counts in the log.
CREATE TABLE planned_workouts (
    id           uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      text        NOT NULL,
    planned_on   date        NOT NULL,
    kind         text        NOT NULL CHECK (kind IN ('gym', 'crossfit', 'run', 'other')),
    title        text        NOT NULL DEFAULT '' CHECK (length(title) <= 120),
    notes        text        NOT NULL DEFAULT '' CHECK (length(notes) <= 2000),
    routine_id   uuid        REFERENCES routines (id) ON DELETE SET NULL,
    run_kind     text        CHECK (run_kind IN ('easy', 'long', 'tempo', 'intervals', 'race', 'other')),
    distance_m   integer     CHECK (distance_m BETWEEN 1 AND 500000),
    duration_s   integer     CHECK (duration_s BETWEEN 1 AND 259200),
    source       text        NOT NULL DEFAULT 'self' CHECK (source IN ('self', 'klift', 'ai')),
    status       text        NOT NULL DEFAULT 'planned' CHECK (status IN ('planned', 'done', 'skipped')),
    created_at   timestamptz NOT NULL DEFAULT now(),
    updated_at   timestamptz NOT NULL DEFAULT now(),
    CHECK (kind = 'run' OR num_nonnulls(run_kind, distance_m, duration_s) = 0),
    CHECK (kind = 'gym' OR routine_id IS NULL)
);
CREATE INDEX planned_workouts_user_date ON planned_workouts (user_id, planned_on);
CREATE INDEX planned_workouts_routine   ON planned_workouts (routine_id) WHERE routine_id IS NOT NULL;

-- The steps of a planned run, as watches take them. Steps with the same block are done `repeats` times together.
CREATE TABLE planned_run_steps (
    id          integer  GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    workout_id  uuid     NOT NULL REFERENCES planned_workouts (id) ON DELETE CASCADE,
    position    smallint NOT NULL,
    block       smallint NOT NULL,
    repeats     smallint NOT NULL DEFAULT 1 CHECK (repeats BETWEEN 1 AND 50),
    kind        text     NOT NULL CHECK (kind IN ('warmup', 'work', 'recovery', 'cooldown')),
    distance_m  integer  CHECK (distance_m BETWEEN 10 AND 100000),
    duration_s  integer  CHECK (duration_s BETWEEN 5 AND 36000),
    CHECK (num_nonnulls(distance_m, duration_s) = 1)
);
CREATE INDEX planned_run_steps_workout ON planned_run_steps (workout_id);

-- What the app asked: how much help you want, and what to plan around. No row = not asked yet.
CREATE TABLE training_profiles (
    user_id        text        PRIMARY KEY,
    level          text        NOT NULL CHECK (level IN ('lifts', 'journal', 'runs', 'coach')),
    gym_days       smallint[]  NOT NULL DEFAULT '{}' CHECK (gym_days <@ '{1,2,3,4,5,6,7}'),       -- 1 = Monday
    crossfit_days  smallint[]  NOT NULL DEFAULT '{}' CHECK (crossfit_days <@ '{1,2,3,4,5,6,7}'),
    runs_per_week  smallint    NOT NULL DEFAULT 0 CHECK (runs_per_week BETWEEN 0 AND 6),
    weekly_run_m   integer     CHECK (weekly_run_m BETWEEN 0 AND 300000),   -- what you run now
    longest_run_m  integer     CHECK (longest_run_m BETWEEN 0 AND 100000),
    goal           text        NOT NULL DEFAULT 'none' CHECK (goal IN ('none', 'fitness', '5k', '10k', 'half', 'marathon')),
    goal_on        date,
    goal_time_s    integer     CHECK (goal_time_s BETWEEN 600 AND 43200),
    watch          text        NOT NULL DEFAULT 'none' CHECK (watch IN ('none', 'garmin', 'apple')),
    updated_at     timestamptz NOT NULL DEFAULT now()
);
