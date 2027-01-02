# Klift: context for Claude

A training log app: Olympic weightlifting, strength work, WODs and bodyweight.
It starts as a mobile-first website (installable on iPhone) and becomes an iPhone app later.
README.md has the full detail. This file holds the status, the decisions and the next steps.

## Status (24 Dec 2026)

- **Live** since 21 Dec in eu-north-1 (the URL is the `app_url` output in the deploy log).
  The first full deploy passed every stage: tests, image, Terraform (bootstrap 14 + app 34
  resources), migrations, rollout and smoke tests. Aurora: PostgreSQL 16.16, 0–2 ACU.
- The AWS account is an AWS "project" account (new sign-up), on the **paid plan** since 21 Dec
  (ADR 0013). AWS manages its organization, so only eu-north-1 works (ADR 0011). Sign-in is
  AWS Builder ID, not root. Local CLI: `aws login --remote --profile klift`, then check
  `aws sts get-caller-identity --profile klift` before running anything.
- GitHub: `jmmn96/klift`, **public**, GitHub Free, all-rights-reserved `LICENSE` (ADR 0009).
  History uses the GitHub noreply email. Keep personal notes and emails out of the repo and logs.
- Ruleset "main: PR + CI": changes reach `main` only through a PR with `test`, `terraform`, `scan`
  and `image` passing; no direct or force pushes, no bypass. PRs also run a read-only `plan` against AWS.
  Every merge to `main` deploys.
- This Mac: Docker runs on Colima with no compose plugin (`docker compose` fails); system
  `python3` is 3.8, `python3.13` is in Homebrew.
- Not verified yet: `docker compose up`, and a restore of the database (README, #97).

## Next steps, in order

Klift is being opened to other people, in the UK and Spain (#51). The owner decided on 24 Dec: 16 or older, and Sign in with Apple as the only
way to sign up at first. **AWS settings (Terraform) change only after the owner says so**; merging code is fine.

1. The AWS side for more users (#97), before anyone is invited.
   Metrics, alarms and dashboards (#111): **the owner writes this Terraform himself**. Help when asked, don't write it.
2. Delete the whole account, sign-in included (#95). Then the same in the iPhone app, which also has to ask for consent (klift-ios #42, #31).
3. Sign in with Apple (#106).
4. Open findings of the repo review: F6 (ADR 0001 omits DSQL/DynamoDB), F9 (make TOTP MFA required; Apple accounts don't use it). Then
   walkthrough step 2 (data model).
5. `docker compose up --build`, then open http://localhost:8000 (AUTH_MODE=dev, no sign-in).
   Needs `brew install docker-compose` (or the compose plugin) on this Mac.

## Decisions

Decision records (ADRs) live in `docs/decisions/`. The index and the rules for writing them
are in `docs/decisions/README.md`. Read the relevant ADR before you change anything it covers:

- 0001: hosting is Lambda + Aurora Serverless v2 at 0 ACU (about $2–5 a month), not EKS. The
  database waits up to ~15 s to wake after 5 idle minutes.
- 0002: Cognito with PKCE. The API checks tokens against keys passed in at deploy (`OIDC_JWKS_JSON`).
- 0003: the API signs in as data-only `klift_app` with IAM tokens.
- 0004: the deploy order is terraform → migrate → API code. Migrations only add things (`tests/test_migrations.py`; an exception says why in
  a `-- not only adding:` line).
- 0005: records are real rep maxes. Never add estimated 1RMs.
- 0006: the name is Klift (`klift` in code). One repo holds the app and its infra.
- 0007: the master password lives only in an RDS-managed secret. The pipeline passes it to
  `klift-migrate` in the invoke payload. Never put it in Terraform state or a Lambda environment.
- 0008: deploys trust pushes to `main` (no GitHub environments on Free). `/readyz` is IAM-only in
  AWS; nothing unauthenticated may touch the database, or Aurora never pauses.
- 0009: the repo is public, all rights reserved; `main` changes only through PRs. Actions logs
  are public: emails go in secrets, `admin_email` is a sensitive Terraform variable.
- 0010: the AWS trust uses GitHub's ID-based subject (`github_subject_prefix`); recreating the repo
  changes it. A new AWS permission for a Lambda also goes in `klift-app-boundary` (bootstrap).
- 0011: Klift runs in eu-north-1 (Stockholm). An AWS-managed policy denies other regions, on the
  paid plan too. Global services (IAM, Route 53, Budgets) still work.
- 0012: superseded by 0013 (1 day of backups on the Free plan).
- 0013: the AWS account is on the paid plan: the Free plan refused Aurora unless created with
  "express configuration", which Terraform cannot set. Aurora keeps 7 days of backups.
- 0014: each exercise has `primary_muscles` / `secondary_muscles` (`text[]`, 18 keys in
  `app/muscles.py`; add keys, never rename). `user_settings.body_type` picks the muscle map body.
- 0015: CSV import of lifts uses the export's columns (`app/importer.py`). Dry run first, then all
  or nothing; duplicates skipped; unknown exercises only with `create_missing`; undo by `import_id`.
  Keep export and import in step: a new export column must also be read by the import.
- 0016: the session is the unit of the log. Every lift and WOD result has a `session_id`; its
  `performed_on` must equal the session's date (a session date change moves them). Migrate runs an
  idempotent repair that attaches rows without a session. CSV `session_start`/`end` need a UTC offset.
- 0017: the API accepts only access tokens (`token_use` other than `access` gets 401). Sign-out
  revokes the refresh token at `/oauth2/revoke` first. `/api/docs` and the OpenAPI JSON exist only in dev.
- 0018: actions pinned to SHAs, Python to hashes (`requirements*.in` → pip-compile on Linux), base images to
  digests; Dependabot with a 7-day cooldown; CI `scan` job (zizmor, pip-audit, Checkov). Only `deploy.yml` on
  `main` may assume the deploy role, which denies deletes of the DB, backups, user pool and user.
- 0019: the rest timer runs in the browser from an end time saved in `localStorage` (`web/timer.js`), with a
  wake lock and beeps, and no push. A set's ✓ starts it: the exercise's `exercise_rest`, else `user_settings.rest_s`
  (default 120 s); warm-ups always 60 s; 0 = no timer; 0–900 s. `PUT /settings` changes only the fields sent.
- 0020: one Python version (3.15) in both Dockerfiles, CI and the locks: change them together. `image.yml` builds
  the Lambda image on arm64 on every PR and calls `/healthz` in it; no push, no AWS.
- 0021: a new lift is filled in from last time. A suggested set (`pre`) is saved only when ticked or typed in; plate and
  −/+ changes don't count. Repeat keeps a plan in `localStorage` (`klift.plan`); the server never sees it.
- 0022: a new record beats every earlier working set of at least as many reps (nothing to beat = no record). Total = best
  real snatch + best real C&J. `/bootstrap` returns `bests` over the whole log; `entries` stops at 2000 lifts.
- 0023: `web/cache.js` keeps the last `/bootstrap` answer in IndexedDB, for one user, deleted at sign-out and at the gate.
  Other calls wait for the fresh log. Raise `V` in `cache.js` when the shape of the bootstrap answer changes.
  `klift.behind` (localStorage) = the copy misses a saved change: the next start waits for the fresh log.
- 0024: routines have their own tables (`routines` → `routine_items` → `routine_sets`), never sessions or lifts. Start copies
  one into `klift.plan`; sessions don't point to it. No weight = the weight from last time. An exercise in a routine can't be deleted.
- 0025: barbell lifts open on the loaded bar with a Bar/Movement switch; no drawing = no picture. The Everkinetic drawings are
  gone (0071).
- 0026: the iPhone app is SwiftUI in its own repo, `klift-ios`; the web app stays. Same Cognito client, returning to
  `klift://auth`. Installed apps lag behind deploys, so `/api/v1` changes only add things.
- 0027 and 0071: Klift draws every built-in exercise itself, with a jointed figure and key positions in cm and degrees, loaded only when
  shown. `web/moves.js` maps the names: `DRAWN` (`web/lifter.js`), `WEIGHTS` (`web/weights.js`) and `GYM` (`web/gym.js`). The owner checks a
  position by eye: show a change before it merges. Not checked yet: the last 30 lifts of #74 and #76.
- 0028: the Train tab opens `#train` (first screen), also while a session is open; `#session` is the open session, reached
  with Continue and when the app opens. Exercises tab = look only: `#exercises`, `#exercises/<id>`. The bar is full at five tabs.
- 0029: the iPhone app does everything the web app does, by the same rules. A changed rule (records, sets, plates, muscles,
  plans, rest) changes in `klift-ios` too, with a test there.
- 0030: the iPhone app alerts with a local notification and logs sets from a Live Activity. The lift being logged can be
  read while the phone is locked; the tokens never can, so saving from the lock screen asks for Face ID.
- 0031: iPhone only: logging shows one set at a time, and Train starts from the muscles that are due (under 7.5 sets in
  7 days, trained in the last 6 weeks). It suggests only routines and sessions that exist.
- 0032: the iPhone app imports `/moves.js` from the live site and calls `moveOf` and `drawMove`: keep their names, arguments and
  the `.move` markup. It keeps a copy of the log that can't be read while the phone is locked.
- 0033: runs, the schedule (`planned_workouts`) and the training profile have their own tables; a plan is never training. `app/planner.py`
  proposes runs by fixed rules and saves nothing. Week 1 = what you run now; no week and no training run grows by more than 10%.
- 0034: a planned week has a ceiling by goal and number of runs (`WEEK_M`; half with 3 runs = 30 km), or what you run now if that is
  more. The long run is at most 60% of the week with 3 runs, else 45% (55% with 2).
- 0035: planned runs and their steps have a pace range (`pace_fast_s`, `pace_slow_s`, s/km) from the goal time, else from the runs of the last six
  weeks (`app/pace.py`; easy runs are read as easy). `/plan/goal` warns when a goal is over 5% too fast. Estimated race times are never
  records. The long run grows by 7% at most from 10 km on.
- 0036: once the log goes back three weeks, the plan starts from the average of the two biggest of the last four weeks, not from the profile.
- 0037: iPhone only: tabs Today, Calendar, Progress, Library; Today shows what is planned first, else the suggestion. Red = do this now, or work done
  on the body map; links and controls have the accent colour, plate colours are for weights only. The web app keeps 0028.
- 0038: iPhone only: the check-in changes today's run by fixed rules (sleep, soreness, leg load). Apple's on-device model only turns words into answers the
  user sees first; it never decides. Sleep, answers and words never leave the phone: don't add them to the API.
- 0039: a route takes its database from `Db` (`user_session`), never `get_session`: it tells Postgres who is asking (`app.user_id`, per
  transaction). A new route needs a case in `tests/test_isolation.py`, which calls every route as another user.
  Row-level security is on for every table: a new one needs a policy, or that test fails. Not set = no rows.
- 0040: `app/limits.py` has the most rows of each kind per account (409 when full). A new table with a user's rows needs a line there.
- 0041: `/export/all.json` and `DELETE /me/data` follow the tables in `app/models.py`. A table under another one (no `user_id`) needs a line in
  `UNDER` in `app/mydata.py`.
- 0042: iPhone only: finishing and deleting a session show at once and are sent when the server answers; every other change still waits for the
  fresh log. A session with no new lift or WOD for 3 hours gets a question, and its suggested end is the last lift.
- 0043: nothing is stored before someone agrees to `web/privacy.html` (16+, UK and Spain; `app/consent.py`, `consents`). When Klift stores something
  new or shares it, change the notice in the same PR, in both languages; raise both versions if people must agree again. The notice is the
  only file with personal data (the owner's name and contact address).
- 0044: iPhone only: Progress compares the heaviest set with the best of at least as many reps ten weeks ago (real records, never estimates). Weight × reps
  ("Work per week") is only on the lift's own screen and is never called a record.
- 0045: `app/request_log.py` writes one JSON line per request: route pattern, status, time, database wait. Never an id, address, user or value in it.
  Metric filters read the fields: add, never rename. The app makes no metrics itself, and monitoring never touches the database. No Prometheus server.
- 0046: `activities` (Pilates, yoga, functional fitness and others) make a trained day and count for nothing else. The app makes their id: `PUT /activities/{id}`.
  `training_profiles.other_days` holds them per weekday; null in a PUT = an older app, so they stay. The planner only knows tired legs, lifting and light days.
- 0047: "Make me a routine" (iPhone): fixed rules on the phone choose from `app/routine_groups.py` (a list by hand, sent by `/bootstrap`; never snatch, clean or jerk). At most
  10 sets for a chosen muscle, 11 for any. A routine's weight follows last time only when that set had at least the planned reps minus 2 (`web/routine.js` and `Plan.swift`).
- 0048: a WOD counts as 3 sets for its primary muscles, 4 at RPE 8.5 or more, and 3 for every 30 minutes when that is more, up to 6; half of it for its
  secondary ones (`wodSets` in `web/app.js`, `Log.sets(of:)` in `klift-ios`). Built-in WODs get their muscles from their movements in
  `app/wod_muscles.py` (a new WOD needs a line there); your own have the ones you choose, a typed-in class WOD in its result. No muscles = not counted.
- 0049: every built-in exercise has a drawing (`tests/test_moves.py` fails without one). Bodyweight, machine, cable and medicine ball exercises are in
  `web/gym.js`: key positions (`seq`: each says only what changes) and what belongs to it (`back`, `mid`, `front`). It uses `draw` of `lifter.js`. The owner
  accepted these 55 without checking them first: show a change before it merges.
- 0050: "Other exercises" (iPhone) shows up to eight routines for the same answers: a fixed mix of `app/routine_groups.py`, never real chance, so tests cover them all. What is
  saved under Routines goes last. An exercise added to the list goes at the end of its group: installed apps take the first.
- 0051: a run counts for the quads and calves, half for the glutes and hamstrings: 1 set for every 30 minutes, up to 3; tempo, intervals, a race or RPE 8.5
  or more: 2, up to 4 (`runSets` in `web/app.js`, `Log.sets(of:)` in `klift-ios`). Other activities count for no muscle (0046).
- 0052: `exercises.timed` = counted in seconds: they are in `reps` of its sets. It never changes for an exercise that exists (`TIMED` in `app/catalogue.py` is for new ones). Longest is the
  record; no 1RM, no weight × seconds. CSV column `unit` (`s`). Show the number with `cnt`/`sec` in `web/app.js`, `Exercise.count` in `klift-ios`: never "reps" by hand.
- 0053: iPhone only: a Run tab for the levels `journal`, `runs` and `coach`. Races per city are a list by hand (`app/races.py`): a date only from the organiser or the city
  council, never from a listing site; change `CHECKED_ON` after going through all of it. `GET /races` never touches the database. A race is a run of kind `race` with a
  `title`; `/bootstrap` has `older_races` (before the 400 days of `runs`). Best times are real races within 3% of the distance, never worked out.
- 0054: `app/races.py` also has the last day to enter (`closes`, or the organiser's rule: `_rt`, `_up`) and `entries` (`open`, `full`, `later`). Only from the organiser, never a guess or
  the day a price goes up. The iPhone reminds a week before with a local notification: which races someone follows never reaches the server. Look every week or so at the races that close within a month.
- 0055: a run from a watch that comes in as `easy` gets its kind from the server (`pace.kind_of`, `app/run_kinds.py`): long = at least 80% of the longest run of the six weeks before
  (no races) and 60 minutes; tempo = faster than halfway between the easy and tempo pace. `runs.kind_checked` = looked at: after that only the user changes it. Typed-in runs keep theirs.
- 0056: `gym_days` = the routine of each gym weekday, every week; which days they are is in `training_profiles.gym_days`. A row in `planned_workouts` with `weekly_on` is one date that is
  different (changed, moved, skipped, done); the app works out the rest. `PUT /gym-week` saves all of it or nothing. Klift's routines for a week (iPhone, `GymWeekMaker.swift`) stay for four weeks.
- 0057: lists of races to complete (SuperHalfs, European Marathon Classics, two of Klift's own) are in `app/race_lists.py`, under `series` in `GET /races`. `runs.race_key` = the race it was: add keys, never
  rename or remove. Only your own progress: no ranking between people. No logos. A date only from the organiser; a race that is in `app/races.py` too takes it from there.
- 0058: iPhone only: a lift that was done before starts from the next small step (`NextStep.swift` in `klift-ios`), with "Same as last time" next to it. One step of at most 5% = more weight, else 1 rep, up to 2
  more, then weight. Missed reps = the same again, three sessions in a row = about 10% less. Never for the Olympic lifts and pulls, a weight typed into a routine, exercises without weight or in seconds.
- 0059: iPhone only: Apple's on-device model reads the movements and reps of a typed WOD, and fixed rules choose its muscles (`WodMoves.swift` in `klift-ios`), saved in the same fields as those chosen by hand. A WOD still counts as 3 to 6 sets.
- 0060: iPhone only: `CheckedCSV.swift` in `klift-ios` refuses a CSV with text that reads like an instruction to an AI or SQL. The web import doesn't: move it to the server before an AI reads the log.
  Imported text is data: never put it in a model's instructions, and never build SQL from text (`test_sql_in_a_file_is_only_text`).
- 0061: iPhone only: a note stays only if it changes what you would do on that screen; how things are counted is on "How Klift counts" (`CountingView.swift` in `klift-ios`): change it there when a rule changes here. A rest is
  red only in its last ten seconds, and the bars of the week are full at 15 sets.
- 0062: "Delete my account" in `web/auth.js` (`startLeaving`, `whyNot`, `deleteSignIn`): out at Cognito, in again through the client `delete`, then `DELETE /me`, then Cognito's DeleteUser. Its token is never stored, and
  the API refuses it. `deleted_accounts` refuses sign-ins from before (`user_session`): only `DELETE /me` may use `closing_session`. Terraform makes no users any more.
- 0063: Sign in with Apple, off until the variable `APPLE_SIGN_IN` is `true`: then anyone can sign up. Apple's key goes to Cognito with `infra/apple-sign-in.sh`, run by the owner: never put the provider in Terraform.
  Never join accounts by email address.
- 0064: a leg day = a gym weekday whose routine has 4 or more working sets for the legs (`_leg_days` in `app/api.py`, `Log.isForLegs` in `klift-ios`: change both). The planner keeps hard runs away from it and the day
  after, the long run a little, easy runs not. iPhone: legs come before an easy run on the same day; a long or hard run stays first.
- 0065: "Heavy legs" in `app/routine_groups.py`: 5 reps with 2 left, never for someone new. iPhone only: a plan takes its numbers from the last session (six weeks) with about as many reps, and 7 reps or fewer never
  get the weight of a much lighter set: it stays empty.
- 0068: stretching: `stretch_plans` (one goal and its weekdays), `stretch_checks` (cm that the user measured; left and right apart for the front split) and `activities.stretch` for a session. The rules, the stretches and the drawings
  are in `klift-ios` (`Stretching.swift`). It is never a trained day, and `other_days` doesn't know the kind: the run planner doesn't look at it.
- 0073 and 0075: no brand names for a kind of training, on a screen, in a text or in the code: WOD and Functional fitness. Only the stored values `crossfit`, `crossfit_days` and `hyrox` stay, in the API and the
  database: installed apps use them, and migrations are never changed.
- 0074: race predictions (`app/predictions.py`, `GET /runs/predictions`) use the same runs and equations as the paces of a plan (`pace.from_runs`): change them there, never next to it. An estimate, never a record. RPE goes before the
  name of a run: 7 or more isn't easy, 4 or less is. `runs.feel` = how it felt, 1 to 5; 0 in a PUT takes it off, null leaves it. Runs of a watch come through Apple Health: no connection with Garmin is needed.
- 0077: iPhone only: when the check-in (0038) shortens or skips today's run, the runs after it follow (`NextRuns.swift` in `klift-ios`). It has the limit for one run of `app/planner.py` (10%, 7% from 10 km on): change both.
  What is missed is never added to another run, and weeks are not cut.
- 0078: a run and a planned run can have a `route` (`{"by", "source", "points"}`), made on the iPhone with Apple Maps. Apple's line may not be kept: for `klift` and `drawn` only Klift's own `corners` are stored, a `line` only
  from the user's GPX file or Apple Health. No `route` in a body = it stays, `points: []` = off; a planned one goes when the distance or run kind changes. Lists have `has_route` and never the points
  (`deferred`). Keeping one needs version 2 of the privacy notice (`consent.ROUTES_SINCE`).
- 0079: API Gateway lets through 50 requests a second (burst 100); Lambda's own limit is raised by hand (README). The sign-in accepts only the live addresses. CloudTrail is in
  `infra/bootstrap`, so a deploy cannot stop it: apply that by hand.

Every change gets a GitHub issue before work starts, with the goal and acceptance criteria as
checkboxes: features (label `enhancement`, plus the user's steps), bug and pipeline fixes (`bug`),
docs (`documentation`). The PR says `Closes #N`. A new feature also gets an ADR in the same change.
The repo is public: no personal data in issues.

After the user approves a plan in plan mode, write an ADR in the same change if the plan
makes a lasting decision: infrastructure, managed services, libraries, the data model or data
access, sign-in or security, build or deploy, or a product rule. Use `docs/decisions/template.md`
and the next free number, and add a row to the index. Set the status to Proposed while you work
and Accepted when the change is done. To reverse an accepted ADR, write a new one that supersedes it;
never rewrite the old decision. Bug fixes and small changes need no ADR; then say in your summary
that none was needed and why. A hook in `.claude/settings.json` adds this reminder each time a
plan is approved.

Other fixed rules: kg everywhere; dumbbell weight is per hand, kettlebell per bell; records
ignore warm-up sets; muscle work counts working sets (primary 1, secondary ½, an L or R set ½,
no warm-ups; a WOD is 3 to 6 sets, ADR 0048; a run up to 4, ADR 0051) and full red is 15 sets a week; Details 1RM/3RM = heaviest working set with
at least 1 or 3 reps (no formulas); every built-in exercise needs its muscles
in `app/muscles.py`; the front end has no build step (plain JS modules); first load is one
`/api/v1/bootstrap` call.

## Layout

`app/` FastAPI app and Lambda handlers · `migrations/` SQL, the source of truth · `web/` front end ·
`tests/` pytest against real Postgres · `docs/decisions/` ADRs · `infra/bootstrap` (state bucket, ECR, GitHub OIDC deploy
role; run once with admin credentials) · `infra/app` (VPC, Aurora, Lambda, HTTP API, Cognito,
budget) · `.github/workflows/` CI and deploy.

## Gotchas

- Lambda rejects OCI image indexes. Build with `provenance: false` and `sbom: false` (deploy.yml does).
- ECR tags are immutable (git SHAs). The pipeline skips the build when the tag already exists.
- The AWS provider must be `~> 6.0`: `min_capacity = 0` needs at least 5.81, and `user_pool_tier` is recent.
- Lambda environment variables are limited to 4 KB in total. The JWKS uses about 1 KB.
- On Python 3.14+ `asyncio.get_event_loop()` raises when there is no loop. Mangum 0.22.0 handles it (it makes one);
  `image.yml` runs the real handler on every PR, so a regression shows there.
- AWS owns this account's organization policies (ADR 0011). "Explicit deny in a service control
  policy" means a region or service AWS blocks, not a bug in our IAM. `FreeTierRestrictionError`
  from RDS means a Free plan limit; the account left the Free plan on 21 Dec (ADR 0013).
- Tests drop and recreate the `public` schema of the test database. Never point `TEST_DATABASE_URL` at real data.
- Never edit `requirements*.txt` by hand: they are pip-compile locks with hashes (README: Dependencies).
  Checkov's lock (`requirements-checkov.txt`) is made with uv, by hand: `checkov-overrides.txt` replaces vulnerable packages it holds back.
  A new Checkov finding fails CI: fix it, or add a skip with its reason to `.checkov.yaml`.
- `infra/bootstrap` changes (deploy and plan roles, boundary) are applied by hand with admin
  credentials, never by the pipeline. Apply them before the PR that needs them merges.
