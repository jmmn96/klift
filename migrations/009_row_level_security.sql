-- Klift schema v9: Postgres keeps each user's rows apart too (ADR 0039).
-- not only adding: it hides every row from code that doesn't set app.user_id. The API has set it in each transaction since
-- PR #98, which was live before this file. Don't roll the API back to a version from before that.

-- app.user_id is the user id from the access token (app/db.py). Not set = no rows. klift_admin owns the tables and isn't limited, so
-- migrations still see everything. The sub-select makes Postgres read the setting once per query, not once per row.

CREATE POLICY own ON lift_entries      USING (user_id = (SELECT current_setting('app.user_id', true)));
CREATE POLICY own ON wod_results       USING (user_id = (SELECT current_setting('app.user_id', true)));
CREATE POLICY own ON sessions          USING (user_id = (SELECT current_setting('app.user_id', true)));
CREATE POLICY own ON bodyweight        USING (user_id = (SELECT current_setting('app.user_id', true)));
CREATE POLICY own ON user_settings     USING (user_id = (SELECT current_setting('app.user_id', true)));
CREATE POLICY own ON exercise_rest     USING (user_id = (SELECT current_setting('app.user_id', true)));
CREATE POLICY own ON routines          USING (user_id = (SELECT current_setting('app.user_id', true)));
CREATE POLICY own ON runs              USING (user_id = (SELECT current_setting('app.user_id', true)));
CREATE POLICY own ON planned_workouts  USING (user_id = (SELECT current_setting('app.user_id', true)));
CREATE POLICY own ON training_profiles USING (user_id = (SELECT current_setting('app.user_id', true)));

-- Built-in exercises and WODs (no owner): everyone reads them, only migrations change them.
CREATE POLICY own ON exercises USING (owner_id = (SELECT current_setting('app.user_id', true)));
CREATE POLICY own ON wods      USING (owner_id = (SELECT current_setting('app.user_id', true)));
CREATE POLICY built_in ON exercises FOR SELECT USING (owner_id IS NULL);
CREATE POLICY built_in ON wods      FOR SELECT USING (owner_id IS NULL);

-- No user of their own: they follow their parent, whose policy decides what the sub-select finds.
CREATE POLICY own ON lift_sets         USING (EXISTS (SELECT FROM lift_entries p WHERE p.id = entry_id));
CREATE POLICY own ON routine_items     USING (EXISTS (SELECT FROM routines p WHERE p.id = routine_id));
CREATE POLICY own ON routine_sets      USING (EXISTS (SELECT FROM routine_items p WHERE p.id = item_id));
CREATE POLICY own ON planned_run_steps USING (EXISTS (SELECT FROM planned_workouts p WHERE p.id = workout_id));

ALTER TABLE lift_entries      ENABLE ROW LEVEL SECURITY;
ALTER TABLE wod_results       ENABLE ROW LEVEL SECURITY;
ALTER TABLE sessions          ENABLE ROW LEVEL SECURITY;
ALTER TABLE bodyweight        ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_settings     ENABLE ROW LEVEL SECURITY;
ALTER TABLE exercise_rest     ENABLE ROW LEVEL SECURITY;
ALTER TABLE routines          ENABLE ROW LEVEL SECURITY;
ALTER TABLE runs              ENABLE ROW LEVEL SECURITY;
ALTER TABLE planned_workouts  ENABLE ROW LEVEL SECURITY;
ALTER TABLE training_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE exercises         ENABLE ROW LEVEL SECURITY;
ALTER TABLE wods              ENABLE ROW LEVEL SECURITY;
ALTER TABLE lift_sets         ENABLE ROW LEVEL SECURITY;
ALTER TABLE routine_items     ENABLE ROW LEVEL SECURITY;
ALTER TABLE routine_sets      ENABLE ROW LEVEL SECURITY;
ALTER TABLE planned_run_steps ENABLE ROW LEVEL SECURITY;
