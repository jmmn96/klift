-- Klift schema v10: who agreed to the privacy notice, to which version and when (ADR 0043). Adds only (ADR 0004): the previous
-- app version ignores the new table.
CREATE TABLE consents (
    user_id    text        NOT NULL,
    version    smallint    NOT NULL CHECK (version >= 0),   -- of the notice; 0 = used Klift before there was one, and has not agreed yet
    agreed_at  timestamptz NOT NULL DEFAULT now(),          -- for version 0: when this file ran
    PRIMARY KEY (user_id, version)
);
CREATE POLICY own ON consents USING (user_id = (SELECT current_setting('app.user_id', true)));
ALTER TABLE consents ENABLE ROW LEVEL SECURITY;

-- Version 0 lets accounts from before keep saving from an app that can't ask yet. The web app asks them all the same.
INSERT INTO consents (user_id, version)
SELECT user_id, 0 FROM (
          SELECT user_id FROM sessions      UNION SELECT user_id FROM lift_entries     UNION SELECT user_id FROM wod_results
    UNION SELECT user_id FROM bodyweight    UNION SELECT user_id FROM user_settings    UNION SELECT user_id FROM exercise_rest
    UNION SELECT user_id FROM routines      UNION SELECT user_id FROM runs             UNION SELECT user_id FROM planned_workouts
    UNION SELECT user_id FROM training_profiles
    UNION SELECT owner_id FROM exercises WHERE owner_id IS NOT NULL
    UNION SELECT owner_id FROM wods      WHERE owner_id IS NOT NULL
) before;
