-- Klift schema v18: accounts that were deleted (ADR 0061). Adds only (ADR 0004): the previous app version ignores the new table.
-- A device that is still signed in has a token for up to an hour. The API refuses every sign-in from before `deleted_at`, so nothing comes back.
-- The id only. app/migrate.py removes a row at the first deploy after a day, when no such token can be left. No user_id column: it is not the user's data, which is gone by then.
CREATE TABLE deleted_accounts (
    sub         text        PRIMARY KEY,
    deleted_at  timestamptz NOT NULL DEFAULT now()
);
CREATE POLICY own ON deleted_accounts USING (sub = (SELECT current_setting('app.user_id', true)));
ALTER TABLE deleted_accounts ENABLE ROW LEVEL SECURITY;
