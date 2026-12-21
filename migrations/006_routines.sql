-- Klift schema v6: routines (ADR 0024). Adds only (ADR 0004): the previous app version
-- ignores the new tables.

-- A session planned beforehand. Starting one copies its name and plan: sessions don't point here,
-- so changing or deleting a routine never touches logged training.
CREATE TABLE routines (
    id          uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     text        NOT NULL,
    name        text        NOT NULL CHECK (length(name) BETWEEN 1 AND 120),
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX routines_user ON routines (user_id);

-- One lift or one named WOD, in order. No cascade from exercises or wods: something a routine
-- uses can't disappear from it silently.
CREATE TABLE routine_items (
    id           integer  GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    routine_id   uuid     NOT NULL REFERENCES routines (id) ON DELETE CASCADE,
    position     smallint NOT NULL,
    exercise_id  integer  REFERENCES exercises (id),
    wod_id       integer  REFERENCES wods (id),
    CHECK (num_nonnulls(exercise_id, wod_id) = 1)
);
CREATE INDEX routine_items_routine  ON routine_items (routine_id);
CREATE INDEX routine_items_exercise ON routine_items (exercise_id) WHERE exercise_id IS NOT NULL;
CREATE INDEX routine_items_wod      ON routine_items (wod_id) WHERE wod_id IS NOT NULL;

-- "3 sets of 5 at 100 kg" is one row. No weight = the weight from last time.
CREATE TABLE routine_sets (
    id          integer      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    item_id     integer      NOT NULL REFERENCES routine_items (id) ON DELETE CASCADE,
    position    smallint     NOT NULL,
    sets        smallint     NOT NULL CHECK (sets BETWEEN 1 AND 20),
    reps        smallint     NOT NULL CHECK (reps BETWEEN 1 AND 1000),
    weight_kg   numeric(6,2) CHECK (weight_kg > 0 AND weight_kg <= 1000),
    is_warmup   boolean      NOT NULL DEFAULT false
);
CREATE INDEX routine_sets_item ON routine_sets (item_id);
