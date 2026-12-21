-- Klift schema v3: remember which CSV import created a lift entry or a custom exercise, so the
-- import can be undone (ADR 0015). Adds only (ADR 0004): the previous app version ignores them.
ALTER TABLE lift_entries ADD COLUMN import_id uuid;   -- NULL = entered in the app
ALTER TABLE exercises    ADD COLUMN import_id uuid;   -- NULL = built-in or created in the app

CREATE INDEX lift_entries_user_import ON lift_entries (user_id, import_id) WHERE import_id IS NOT NULL;
