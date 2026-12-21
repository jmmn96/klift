-- Klift schema v5: rest timer (ADR 0019). Adds only (ADR 0004): the previous app version
-- ignores the new column and table.

-- Rest after a working set when the exercise has no rest time of its own. 0 = no automatic timer.
ALTER TABLE user_settings
    ADD COLUMN rest_s smallint NOT NULL DEFAULT 120 CHECK (rest_s BETWEEN 0 AND 900);

-- A user's own rest time for one exercise (built-in or custom). 0 = no automatic timer.
-- Deleting a custom exercise, or undoing the import that made it, removes its rest time.
CREATE TABLE exercise_rest (
    user_id      text        NOT NULL,
    exercise_id  integer     NOT NULL REFERENCES exercises (id) ON DELETE CASCADE,
    rest_s       smallint    NOT NULL CHECK (rest_s BETWEEN 0 AND 900),
    updated_at   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, exercise_id)
);
CREATE INDEX exercise_rest_exercise ON exercise_rest (exercise_id);
