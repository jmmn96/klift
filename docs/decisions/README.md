# Decision records

Each file records one decision that is hard to reverse or that shapes later work: what we
chose, what we rejected, and what it costs us. Git keeps the history; pull requests review it.

| # | Decision | Status | Date |
|---|---|---|---|
| [0001](0001-hosting-lambda-aurora-serverless.md) | Host on Lambda + Aurora Serverless v2 at 0 ACU, not EKS | Accepted | 2026-12-16 |
| [0002](0002-auth-cognito-pkce-static-jwks.md) | Cognito with PKCE; the API checks tokens against keys passed in at deploy | Accepted | 2026-12-16 |
| [0003](0003-database-access-iam-app-role.md) | The API signs in to Postgres as a data-only role with IAM tokens | Accepted; partly superseded by 0007 | 2026-12-16 |
| [0004](0004-deploy-order-migrate-before-rollout.md) | Deploy order: infra, then migrations, then code; migrations only add | Accepted | 2026-12-16 |
| [0005](0005-records-actual-rep-maxes.md) | Records show real rep maxes, never estimated 1RMs | Accepted | 2026-12-15 |
| [0006](0006-name-klift-single-repo.md) | Name the product Klift; keep app and infra in one repo | Accepted | 2026-12-18 |
| [0007](0007-master-password-rds-managed-secret.md) | Keep the master password in an RDS-managed secret; the pipeline hands it to migrate | Accepted | 2026-12-18 |
| [0008](0008-deploy-from-main-iam-only-readyz.md) | Deploy from main without GitHub environments; only the pipeline may call /readyz | Accepted | 2026-12-18 |
| [0009](0009-public-repo-all-rights-reserved.md) | Make the repo public, all rights reserved; protect main with a ruleset | Accepted | 2026-12-18 |
| [0010](0010-deploy-role-ids-and-boundary.md) | Trust GitHub by immutable repo ID; cap the roles the pipeline creates | Accepted | 2026-12-20 |
| [0011](0011-region-eu-north-1-free-plan.md) | Run in eu-north-1, the only region the AWS Free plan allows | Accepted | 2026-12-20 |
| [0012](0012-aurora-backups-one-day-free-plan.md) | Keep 1 day of Aurora backups while on the Free plan | Superseded by 0013 | 2026-12-20 |
| [0013](0013-aws-paid-plan-seven-day-backups.md) | Move the AWS account to the paid plan; keep 7 days of Aurora backups | Accepted | 2026-12-21 |
| [0014](0014-muscle-targets-and-muscle-map.md) | Store target muscles per exercise; show a muscle map counted in working sets | Accepted; WODs count since 0048 | 2026-12-21 |
| [0015](0015-csv-import-of-lifts.md) | Import old lifts from CSV in the export's format, all or nothing, with undo | Accepted | 2026-12-21 |
| [0016](0016-sessions-as-the-unit-of-training.md) | Sessions are the unit of the log (lifts and WODs, start/finish); Details shows last sets and real 1RM/3RM | Accepted | 2026-12-21 |
| [0017](0017-access-tokens-only-revoke-on-sign-out.md) | The API accepts only access tokens; sign-out revokes the refresh token; API docs only in dev | Accepted | 2026-12-21 |
| [0018](0018-pipeline-supply-chain-and-deploy-role-limits.md) | Pin what the pipeline runs (SHAs, hashes, digests; 7-day cooldown); scan in CI; only deploy.yml may deploy, and never delete | Accepted | 2026-12-21 |
| [0019](0019-rest-timer.md) | Run the rest timer in the browser from a saved end time; rest times per user and exercise; warm-ups rest 60 s | Accepted | 2026-12-21 |
| [0020](0020-one-python-version-image-built-on-prs.md) | Use one Python version everywhere (3.15); build the Lambda image on every pull request | Accepted | 2026-12-21 |
| [0021](0021-suggested-sets-and-plans.md) | Fill in the sets from last time; save only the ones ticked or typed; a repeated session is a plan on the device | Accepted | 2026-12-21 |
| [0022](0022-new-records-and-total.md) | A new record beats every earlier set of at least as many reps; the total is best snatch plus best clean & jerk | Accepted | 2026-12-21 |
| [0023](0023-copy-of-the-log-on-the-device.md) | Keep a copy of the log on the device, deleted at sign-out, so the app opens while the database wakes | Accepted | 2026-12-21 |
| [0024](0024-routines.md) | Keep routines on the server in their own tables; starting one copies it into the session's plan | Accepted | 2026-12-21 |
| [0025](0025-moving-drawings-of-lifts.md) | Show lifts as two-pose drawings adapted from Everkinetic (CC BY-SA 4.0), served by Klift; barbell lifts open on the loaded bar | Accepted | 2026-12-22 |
| [0026](0026-iphone-app-in-swiftui.md) | Build the iPhone app in SwiftUI in its own repo, `klift-ios`; same Cognito client, back to `klift://auth` | Accepted; first-version scope replaced by 0029 | 2026-12-22 |
| [0027](0027-draw-lifts-as-a-jointed-figure.md) | Draw the lifts nobody offers for free ourselves: a jointed figure in code, moved between key positions the owner checked | Accepted | 2026-12-22 |
| [0028](0028-train-first-screen-and-exercises-tab.md) | The Train tab always opens the first screen, with Continue for an open session; exercises get their own tab | Accepted; for the iPhone app changed by 0037 | 2026-12-22 |
| [0029](0029-iphone-app-does-what-the-web-app-does.md) | The iPhone app does everything the web app does, by the same rules, in native screens | Accepted | 2026-12-22 |
| [0030](0030-iphone-rest-timer-and-lock-screen-logging.md) | On the iPhone, alert at the end of a rest with a local notification, and log sets from a Live Activity; saving needs Face ID | Accepted | 2026-12-22 |
| [0031](0031-iphone-log-one-set-at-a-time-start-from-the-body.md) | On the iPhone, log one set at a time on a full screen, and start from the muscles that are due | Accepted; for the iPhone app changed by 0037 and 0069 | 2026-12-22 |
| [0032](0032-iphone-drawings-from-the-web-app-and-a-copy-of-the-log.md) | On the iPhone, show the web app's own drawings in a web view, and keep a protected copy of the log | Accepted | 2026-12-22 |
| [0033](0033-hybrid-training-runs-schedule-and-a-rule-planner.md) | Log runs, keep a schedule, and plan runs around the gym by fixed rules the user accepts; no AI | Accepted; weekly ceiling added by 0034, paces and a slower long run by 0035; the four-week average replaced by 0036 | 2026-12-23 |
| [0034](0034-weekly-ceiling-for-planned-running.md) | Give planned running a weekly ceiling by goal and number of runs; who runs more stays there | Accepted | 2026-12-23 |
| [0035](0035-training-paces-from-a-goal-time-or-real-runs.md) | Give planned runs a pace from a goal time or real runs, check the goal, add race pace; the long run grows by 7% from 10 km on | Accepted | 2026-12-23 |
| [0036](0036-start-the-run-plan-from-normal-weeks.md) | Start the run plan from the two biggest of the last four weeks, not their average | Accepted | 2026-12-23 |
| [0037](0037-iphone-four-tabs-planned-first-one-meaning-for-red.md) | On the iPhone: four tabs, Today starts from the plan, and red means "do this now" or work done on the body | Accepted; a fifth tab for runners by 0053 | 2026-12-23 |
| [0038](0038-check-in-rules-decide-on-device-model-reads.md) | On the iPhone, change today's run to sleep, soreness and the gym: rules decide, an on-device model only reads your words, nothing leaves the phone | Accepted; the runs after today changed by 0077 | 2026-12-23 |
| [0039](0039-row-level-security.md) | Keep each user's rows apart in Postgres too, with row-level security; a test calls every route as another user | Accepted | 2026-12-23 |
| [0040](0040-ceiling-per-account.md) | Give each account a ceiling on what it can store, far above real use; names in any script | Accepted | 2026-12-23 |
| [0041](0041-export-everything-delete-everything.md) | Let users export everything as one JSON file, and delete everything but the sign-in | Accepted | 2026-12-23 |
| [0042](0042-iphone-finish-and-delete-at-once-ask-about-a-forgotten-session.md) | On the iPhone, finish and delete a session at once and send it later, and ask about a session with nothing new for 3 hours | Accepted; lifts too by 0069 | 2026-12-23 |
| [0043](0043-privacy-notice-and-consent-before-storing.md) | Ask for age (16), country (UK, Spain) and consent before anything is stored; the API checks it | Accepted | 2026-12-24 |
| [0044](0044-iphone-progress-shows-real-records-and-work-next-to-them.md) | On the iPhone, show how a real record moved in ten weeks, and the work (weight × reps) next to it on the lift's own screen | Accepted | 2026-12-24 |
| [0045](0045-cloudwatch-and-a-request-log-no-prometheus-server.md) | Watch Klift with CloudWatch, PromQL and one log line per request; no Prometheus server | Proposed | 2026-12-24 |
| [0046](0046-other-activities-count-as-training-days-and-for-the-planner.md) | Know more kinds of training, such as Pilates and functional fitness: they make a trained day, and the run planner knows if they leave tired legs | Accepted | 2026-12-24 |
| [0047](0047-routines-made-by-fixed-rules.md) | Make a routine from muscles, time and equipment, by fixed rules on the phone; a weight follows last time only for about as many reps | Accepted | 2026-12-24 |
| [0048](0048-wods-count-on-the-muscle-map.md) | Count a WOD as 3 to 6 sets, by its time and effort, for the muscles it works most, which follow from its movements; for your own WODs you choose them | Accepted | 2026-12-24 |
| [0049](0049-every-built-in-exercise-has-a-drawing.md) | Every built-in exercise has a moving drawing: bodyweight, machine and cable exercises are drawn by Klift too, with their equipment | Accepted | 2026-12-25 |
| [0050](0050-several-routines-for-the-same-answers.md) | Offer up to eight routines for the same answers, always the same ones; what is saved goes last | Accepted | 2026-12-25 |
| [0051](0051-runs-count-for-the-legs.md) | Count a run for the legs by its time: 1 set for every 30 minutes, 2 when it is hard, for less than a WOD | Accepted | 2026-12-25 |
| [0052](0052-count-seconds-in-the-place-of-reps.md) | Count some exercises in seconds, such as the plank: the exercise says so, and the number stays in the place of the reps | Accepted | 2026-12-26 |
| [0053](0053-iphone-run-tab-and-a-race-list-by-hand.md) | On the iPhone, a Run tab for who runs with Klift; races per city are a list by hand with dates from the organisers, and a race is a run with a name | Accepted | 2026-12-25 |
| [0054](0054-remind-of-the-last-day-to-enter-a-race-from-the-phone.md) | Keep the last day to enter a race in the race list; the iPhone reminds people a week before, unless the race is full | Accepted | 2026-12-26 |
| [0055](0055-the-kind-of-a-run-from-a-watch-comes-from-its-pace.md) | Give a run from a watch its kind (easy, tempo, long) from its distance and pace, next to your own runs; old runs change once |
| [0056](0056-gym-days-repeat-every-week.md) | Gym days repeat every week, each with a routine, and one date can be different; Klift can make the routines for four weeks |
| [0057](0057-lists-of-races-to-complete.md) | Lists of races to complete, such as the SuperHalfs: your own progress, from the runs in your log, and no ranking |
| [0058](0058-suggest-the-next-small-step.md) | Suggest the next small step for a lift that was done before: weight when the step is small, else reps first; less after three misses |
| [0059](0059-the-iphone-reads-the-movements-of-a-typed-wod.md) | On the iPhone, Apple's model reads the movements and reps of a typed WOD, and rules choose its muscles; Today shows the muscles you used |
| [0060](0060-refuse-a-csv-with-instructions-for-an-ai-or-a-database.md) | On the iPhone, refuse a CSV with text that reads like an instruction to an AI or a database; the server stores such text as text |
| [0061](0061-iphone-say-it-once-and-red-only-when-it-is-time.md) | On the iPhone, a rule is explained once ("How Klift counts"); a rest is grey until its last ten seconds; − and + stand next to their number; the bars of the week are full at 15 sets |
| [0062](0062-delete-the-sign-in-with-a-client-of-its-own.md) | Delete a sign-in with the user's own token, from a Cognito client that is only for that; older sign-ins are refused; Terraform no longer makes the owner's |
| [0063](0063-sign-in-with-apple-behind-a-switch.md) | Sign in with Apple through Cognito, off until a switch is set; Apple's key goes to Cognito by a script, never into Terraform; accounts are never joined by email |
| [0064](0064-hard-runs-away-from-leg-days-and-legs-before-an-easy-run.md) | Plan hard runs away from leg days; on a day with an easy run the legs come first |
| [0065](0065-heavy-legs-and-weights-from-about-as-many-reps.md) | A heavy leg routine for people who run; a plan takes its weights from a session with about as many reps |
| [0066](0066-iphone-remember-the-apple-health-choice-after-a-sign-out.md) | On the iPhone, the choice about Apple Health is kept after a sign-out, for the same person only; where it was never answered, Today asks once |
| [0067](0067-the-iphone-app-is-yours-and-takes-fewer-taps.md) | On the iPhone, Today is a platform with a lifter in your colour; Start opens the first set, and a record shows in the rest; first-day questions, a month to look back on, widgets and app icons | Accepted; logging a session changed by 0069 
| [0068](0068-stretching-towards-a-goal-you-measure.md) | Stretch towards a goal you measure in cm: the measurement chooses the stretches, how it felt chooses the seconds; not a trained day, and after lifting |
| [0069](0069-iphone-the-session-is-one-list-and-lifts-are-sent-later.md) | On the iPhone, an open session is one list of lifts and sets, and lifts are sent later, so saving never waits | Accepted | 2026-12-30 |
| [0070](0070-iphone-other-workouts-from-apple-health.md) | On the iPhone, other workouts from Apple Health come in as activities, only after a yes of their own; once each, and not next to a session logged in Klift |
| [0071](0071-one-drawing-style-for-every-exercise.md) | Draw every exercise with Klift's own figure: one smooth movement, step-ups and walking lunges whole; the Everkinetic pictures are not shown any more | Accepted | 2026-12-30 |
| [0072](0072-choose-the-view-of-a-session.md) | On the iPhone, you choose how an open session looks: the whole list or one set at a time; both save the same way | Accepted | 2026-12-30 |
| [0073](0073-say-wod-not-crossfit.md) | What people see says WOD, never CrossFit, which is a trademark; `crossfit` stays in the code, the API and the database | Accepted | 2027-01-01 |
| [0074](0074-race-predictions-and-how-a-run-felt.md) | Predict race times from the runs in the log, next to the goal; ask how hard a run was and how it felt, and read it by that | Proposed | 2027-01-01 |
| [0075](0075-say-functional-fitness-not-a-brand-name.md) | Say functional fitness, never HYROX, and keep both brand names out of the code; the stored values stay | Accepted | 2027-01-01 |
| [0076](0076-xcode-cloud-checks-the-iphone-app.md) | Xcode Cloud is the check a PR of the iPhone app needs; TestFlight builds and the UI tests stay on the Mac | Accepted | 2027-01-01 |
| [0077](0077-the-next-runs-follow-the-check-in.md) | On the iPhone, when the check-in shortens or skips today's run, a hard run tomorrow waits and later long runs grow from what was really run; weeks are not cut | Accepted | 2027-01-02 |
| [0078](0078-routes-from-apple-maps-kept-as-corner-points.md) | Make run routes with Apple Maps on the phone, and keep them as corner points; version 2 of the privacy notice | Accepted | 2027-01-02 |
| [0079](0079-room-for-more-people-and-a-record-of-the-account.md) | Higher request limits for several people at once, only the live addresses for sign-in, and a CloudTrail trail that a deploy cannot touch | Accepted | 2027-01-02 |
| [0080](0080-the-iphone-app-in-english-and-spanish.md) | The iPhone app is in English and Spanish and translates on the phone; what is stored or sent stays English | Accepted | 2027-01-02 |
| [0081](0081-iphone-three-shapes-for-every-screen.md) | On the iPhone, every screen has one of three shapes from one file: a dark top with the one thing, rows on a light sheet, and white cards for what asks you something | Accepted | 2027-01-02 |

## When to write one

Write an ADR when a change:

- picks or replaces infrastructure, a managed service, a library or a framework
- changes the data model in a way that is hard to undo, or how data is accessed
- changes sign-in, permissions or security boundaries
- changes how code is built, tested or deployed
- sets a product rule the app enforces (units, how records are counted, scoring)

A bug fix, a refactor with no behaviour change, or a new screen that follows existing
patterns does not need one.

## How

1. Copy [template.md](template.md) to `NNNN-short-title.md`, using the next free number.
2. Fill it in. Name the options you rejected and why: they are the most useful part later.
3. Add a row to the table above.
4. Commit it in the same pull request as the change it describes.

Never rewrite the decision in an accepted ADR. When a decision changes, write a new ADR,
set the old one's status to `Superseded by NNNN` and link both ways.
