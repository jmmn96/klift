# 0039. Keep each user's rows apart in Postgres too, with row-level security

- **Status:** Proposed
- **Date:** 2026-12-23
- **Related:** issue #90, #51; ADR 0003 (the limited role), ADR 0004 (deploy order)

## Context

Klift gets more than one user. Until now only the API keeps them apart: each query filters on the user id from the access token. That works
today on every route, but it depends on every future query having its filter.

## Decision

Postgres checks it as well. Two parts, in this order:

1. **The API says who is asking.** Every route gets its database session from `user_session` (`app/api.py`). At the start of each
   transaction `app/db.py` sets `app.user_id` to the user id from the token, for that transaction only.
2. **The database refuses the rest** (migration 009). Tables with a `user_id` show and accept only rows of `app.user_id`. Tables under them
   (sets, routine items, run steps) follow their parent. Built-in exercises and WODs (`owner_id` is empty) can be read by everyone and
   changed by nobody but the migrations. Without `app.user_id` there are no rows: a forgotten setting shows an empty log, never someone
   else's.

The filters in the API stay. `tests/test_isolation.py` calls every route as another user, and takes the list of routes from the API, so a
new route without a case fails.

## Options considered

| Option | For | Against |
|---|---|---|
| Filters in the API and row-level security | A mistake in one layer is caught by the other. No cost, no new service | One small extra statement per transaction; every new table needs a policy |
| Filters only, with the test over every route | Nothing new in the database | The test covers the routes, not a script or a query it doesn't reach |
| One schema or database per user | The strongest wall | Migrations for each user; far too much for this app |
| Allow everything when `app.user_id` is missing | One deploy instead of two | The mistake it should catch is exactly the one it would let through |

## Consequences

- Part 1 has to be live before part 2 merges: migrations run before the new code (ADR 0004), and code that doesn't say who is asking would
  see an empty log. For the same reason, don't roll the API back to a version from before part 1.
- `klift_admin` owns the tables, so migrations and the repair step still see every row.
- It guards against a forgotten filter, not against someone who can run their own SQL as `klift_app`: they could set `app.user_id` too.
- The tests run as a limited role like `klift_app`. As the owner of the tables they would not notice a missing policy.
- On a log of 19,500 sets the first load took as long as before (0.4 s, local test).
