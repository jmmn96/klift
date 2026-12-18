-- Klift schema v1. Applied by `python -m app.migrate` (see app/migrate.py).
-- Requires PostgreSQL 13+ (gen_random_uuid is built in).

-- Exercise catalogue. owner_id NULL = built-in, otherwise a user's custom exercise.
CREATE TABLE exercises (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    slug        text        NOT NULL,
    name        text        NOT NULL CHECK (length(name) BETWEEN 1 AND 120),
    category    text        NOT NULL,
    equipment   text        NOT NULL CHECK (equipment IN
                    ('barbell','dumbbell','kettlebell','bodyweight','machine','cable','medicine_ball','other')),
    unilateral  boolean     NOT NULL DEFAULT false,
    aliases     text[]      NOT NULL DEFAULT '{}',
    owner_id    text,
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX exercises_builtin_slug ON exercises (slug) WHERE owner_id IS NULL;
CREATE UNIQUE INDEX exercises_owner_slug   ON exercises (owner_id, slug) WHERE owner_id IS NOT NULL;

-- One row per exercise performed on a day. Sets hang off it.
CREATE TABLE lift_entries (
    id            uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       text        NOT NULL,
    performed_on  date        NOT NULL,
    exercise_id   bigint      NOT NULL REFERENCES exercises (id),
    notes         text        NOT NULL DEFAULT '' CHECK (length(notes) <= 2000),
    created_at    timestamptz NOT NULL DEFAULT now(),
    updated_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX lift_entries_user_date ON lift_entries (user_id, performed_on DESC, created_at);
CREATE INDEX lift_entries_user_ex   ON lift_entries (user_id, exercise_id, performed_on);

CREATE TABLE lift_sets (
    id         bigint       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    entry_id   uuid         NOT NULL REFERENCES lift_entries (id) ON DELETE CASCADE,
    position   smallint     NOT NULL CHECK (position >= 1),
    weight_kg  numeric(6,2) NOT NULL DEFAULT 0 CHECK (weight_kg >= 0),   -- per hand for dumbbells, per bell for kettlebells
    reps       smallint     NOT NULL CHECK (reps BETWEEN 1 AND 1000),
    rpe        numeric(3,1) CHECK (rpe BETWEEN 1 AND 10),
    side       char(1)      CHECK (side IN ('L','R')),
    is_warmup  boolean      NOT NULL DEFAULT false,
    UNIQUE (entry_id, position)
);

-- WOD definitions: built-in benchmarks (owner_id NULL) and a user's saved workouts.
CREATE TABLE wods (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    slug         text        NOT NULL,
    name         text        NOT NULL CHECK (length(name) BETWEEN 1 AND 120),
    category     text        NOT NULL DEFAULT 'custom' CHECK (category IN ('girl','hero','benchmark','custom')),
    score_type   text        NOT NULL CHECK (score_type IN ('time','rounds_reps','reps','load','calories','distance')),
    description  text        NOT NULL CHECK (length(description) <= 4000),
    time_cap_s   integer     CHECK (time_cap_s > 0),
    owner_id     text,
    created_at   timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX wods_builtin_slug ON wods (slug) WHERE owner_id IS NULL;
CREATE UNIQUE INDEX wods_owner_slug   ON wods (owner_id, slug) WHERE owner_id IS NOT NULL;

-- A WOD result. wod_id is NULL for a one-off class WOD (title + description hold it).
CREATE TABLE wod_results (
    id            uuid         PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       text         NOT NULL,
    performed_on  date         NOT NULL,
    wod_id        bigint       REFERENCES wods (id),
    title         text         NOT NULL CHECK (length(title) BETWEEN 1 AND 120),
    description   text         NOT NULL DEFAULT '' CHECK (length(description) <= 4000),
    score_type    text         NOT NULL CHECK (score_type IN ('time','rounds_reps','reps','load','calories','distance')),
    time_s        integer      CHECK (time_s > 0),
    rounds        integer      CHECK (rounds >= 0),
    reps          integer      CHECK (reps >= 0),
    load_kg       numeric(6,2) CHECK (load_kg >= 0),
    amount        numeric(8,1) CHECK (amount >= 0),          -- calories or metres
    capped        boolean      NOT NULL DEFAULT false,        -- hit the time cap on a for-time WOD
    scale         text         NOT NULL DEFAULT 'rx' CHECK (scale IN ('rx','scaled','rx_plus')),
    rpe           numeric(3,1) CHECK (rpe BETWEEN 1 AND 10),
    notes         text         NOT NULL DEFAULT '' CHECK (length(notes) <= 2000),
    created_at    timestamptz  NOT NULL DEFAULT now(),
    updated_at    timestamptz  NOT NULL DEFAULT now(),
    CONSTRAINT wod_results_score_present CHECK (
           (score_type = 'time'        AND ((NOT capped AND time_s IS NOT NULL) OR (capped AND reps IS NOT NULL)))
        OR (score_type = 'rounds_reps' AND rounds IS NOT NULL)
        OR (score_type = 'reps'        AND reps IS NOT NULL)
        OR (score_type = 'load'        AND load_kg IS NOT NULL)
        OR (score_type IN ('calories','distance') AND amount IS NOT NULL)
    )
);
CREATE INDEX wod_results_user_date ON wod_results (user_id, performed_on DESC, created_at);
CREATE INDEX wod_results_user_wod  ON wod_results (user_id, wod_id);

CREATE TABLE bodyweight (
    user_id      text         NOT NULL,
    measured_on  date         NOT NULL,
    weight_kg    numeric(5,2) NOT NULL CHECK (weight_kg BETWEEN 20 AND 400),
    created_at   timestamptz  NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, measured_on)
);
