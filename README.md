# Klift

A training log for Olympic weightlifting, strength work, WODs and bodyweight.
It is a mobile-first web app that you can add to an iPhone home screen. Its API is built so
that a native iOS app can use it later with no changes.

- **Train** (first screen): this week, one Start button, your latest record, and **Repeat** for
  earlier sessions, which lists their lifts as a plan (ADR 0021). While a session is open, **Continue** goes back to it (ADR 0028).
- **Routines**: write a session beforehand (lifts with their sets, and WODs), then tap Start at the gym. Leave the
  weight empty to use the one from last time, if you did about as many reps then (ADR 0047). **Save as routine** makes one from a session (ADR 0024).
- **Session**: add lifts and WODs to it, then Finish. It records start, finish and duration; past
  sessions can be added without times. Tap a lift for its **Details**: the sets from last time, your real 1RM and 3RM (heaviest working set of at least
  1 or 3 reps, with its date).
- **Lift** (inside a session): the sets from last time are filled in; tick the ones you do, or type (kg, reps,
  RPE, warm-up flag, left/right for one-sided moves). The loaded bar stays on screen in competition
  plate colours: tap plates to add or remove them. A new record gets its own screen and an image
  to share (ADR 0022). Tap a set's ✓
  when it's done to start the **rest timer**: the exercise's own rest time (default 2:00, or Off),
  60 s after a warm-up. Rest times are saved to your account.
- **Timer**: a general countdown from the header button, on any tab, with presets or a custom
  time. A bar above the tabs shows the time left, with −15 s, +15 s, pause and skip; it beeps
  and keeps the screen on while it runs (ADR 0019).
- **Runs and a schedule** (API only for now, the iPhone app comes first): log runs, plan your week, and get runs proposed
  around your gym and WOD days by fixed, careful rules. Nothing is planned until you accept it (ADR 0033).
- **Exercises**: look up any exercise without starting a lift: its moving drawing (every built-in one has it, ADR 0049), muscles, last
  sets, real 1RM and 3RM (ADR 0028).
- **Exercise library**: 211 movements. Every snatch, clean and jerk variant (hang, high-hang,
  block, pause, deficit, power, muscle, split, tall, drop snatch), jerk balance, snatch balance,
  pulls, halting deadlifts, squats, gymnastics, KB/DB work, single-arm and machine
  accessories, and the physio rehab moves.
  Search accepts aliases (C&J, OHS, HPC, T2B) and muscles (hamstrings, arms, upper back): a name goes first, then what mainly works
  the muscle, then what also does. Or choose a muscle from the list. Add your own, including complexes.
- **WODs**: 18 benchmarks (Fran, Grace, Isabel, Diane, Elizabeth, Amanda, Helen, Karen, Jackie,
  Annie, Nancy, Kelly, Angie, Cindy, Mary, Murph, DT, Fight Gone Bad), class WODs typed in as
  written, and your own named WODs. Scores: time (or capped + reps), rounds + reps, reps, load,
  calories, distance. Rx / Scaled / Rx+, with bests per scale.
- **Records**: best snatch, clean & jerk and total, then every lift with its trend. For each lift:
  heaviest working set per rep count (no 1RM estimates), top set per session, and a
  percentage table with plates per side.
- **Body**: daily weigh-ins with a 7-day average and 4-week change, and a **muscle map**: a male
  or female body (your choice, saved to your account), front and back, coloured from white (grey in dark mode) to red
  by working sets per muscle over 7, 30 or 90 days. Full red is 15 sets a week or more. Tap a
  muscle to see which lifts and WODs worked it. Every exercise and built-in WOD lists its primary and secondary muscles;
  you can set them on your own exercises and WODs. A WOD counts as 3 to 6 sets, more when it is long or hard, and a run
  as up to 4 for the legs.
- **History**: grouped by session (title, date, duration); filter, tap for details and edit, delete with undo.
- **Settings**: account, CSV export of lifts, and **CSV import** of old lifts in the same format, with a preview, all-or-nothing import and undo (see below).

## How the website works

1. Your phone opens the site. One Lambda function sends back the web app: `index.html`,
   `app.js`, `styles.css` and the icons. There is no build step. The files in `web/` are served as they are.
2. `app.js` asks `/api/v1/config` how to sign in, then sends you to the Cognito sign-in page
   (Authorization Code + PKCE). Cognito sends you back with a code. The page swaps the code for
   a token and keeps the token in the browser.
3. Every data call goes to `/api/v1/...` on the same domain with `Authorization: Bearer <token>`.
   The API checks the token's signature against the Cognito keys. Then it reads and writes Postgres,
   always filtered by your user id.
4. On first load the app makes a single call, `/api/v1/bootstrap`, which returns everything. Later calls are one per action.
   A copy of that answer stays on the device, so the next visit opens at once while the database
   wakes; signing out deletes it (ADR 0023).
5. Tabs are hash routes (`#train`, `#session` for the open session, `#exercises`, `#exercises/<exercise id>`, `#history`, `#records`, `#records/<exercise id>`, `#body`, plus `#wod` and `#settings`; old `#lift` links
   open `#session`). The open session and an unsaved lift draft are kept in the browser, so a
   page reload at the gym loses nothing. Finish, Close and opening another session save the open
   lift first; only Cancel throws it away.

## Where Postgres lives

**Amazon Aurora Serverless v2 (PostgreSQL 16)** runs in two private subnets in
eu-north-1 (Stockholm): AWS manages the account's region policy and allows only that region (ADR 0011).
Nothing on the internet can reach it. The minimum capacity is **0 ACUs**: after 5 minutes with no
connections the database pauses, and you pay only for storage. The first request after a pause
waits up to about 15 seconds while it resumes. The app retries the connection and tells you it is
"waking the database". Backups are kept for 7 days (ADR 0013). Locally, docker-compose runs Postgres 16 in a container.

## AWS architecture (cheapest setup)

```
iPhone / browser ──HTTPS──> API Gateway HTTP API ──> Lambda "klift-api" (arm64 container)
                                                        │  serves web/ + /api/v1 (FastAPI via Mangum)
                                                        │  IAM-token login as klift_app (no password)
                                    private subnets ──> Aurora Serverless v2, PostgreSQL 16, min 0 ACU
Sign-in: Cognito user pool (Lite plan)        Deploy: GitHub Actions ──OIDC──> AWS (no stored keys)
Lambda "klift-migrate" (same image) applies migrations before each rollout.
```

There is no NAT gateway, no load balancer, no Kubernetes control plane and no public IP. The
Lambda functions need no internet access: the Cognito signing keys go in as an environment
variable, and IAM database tokens are signed locally.

### What it costs

| Item | Monthly cost for one person |
|---|---|
| Aurora Serverless v2 compute | $0 while paused. About $0.14 per ACU-hour at 0.5 ACU while awake. About 1 hour awake a day ≈ $2 |
| Aurora storage + I/O | About $0.11 per GB-month. Your log stays under 1 GB for years |
| Lambda | Inside the free tier (1M requests and 400,000 GB-seconds a month) |
| API Gateway HTTP API | About $1 per million requests: pennies |
| Cognito (Lite plan) | Free up to 10,000 monthly active users |
| ECR, CloudWatch Logs | Pennies (15 images kept, logs kept 14 days) |
| Secrets Manager (RDS-managed master password) | $0.40 |
| CloudTrail (who did what in the account, kept a year) | The trail is free; its files are pennies |
| "Database awake 6 h" alarm + SNS email | Free tier (10 alarms; email is free) |
| **Total** | **About $2–5** |

For comparison: the EKS control plane alone is $0.10 an hour (about $73 a month), before nodes,
a load balancer, a NAT gateway and RDS. An always-on RDS db.t4g.micro in Stockholm costs about $12 a
month plus storage. It has no cold start, so pick it if the 15-second wake-up annoys you.
A budget alert in `infra/app/budget.tf` emails you at 80% (forecast) and 100% (actual) of $10.
The cheap price depends on the database pausing. Anything that connects more often than every
5 minutes keeps it awake (about $45–50 a month), so nothing reachable without a token touches the
database: `/readyz` is IAM-only in AWS, and a test checks that unauthenticated API calls never
open a connection. A CloudWatch alarm emails you if the database has not paused for 6 hours.

## Repository layout

| Path | What |
|---|---|
| `app/` | FastAPI API, auth, migration runner, exercise and WOD catalogue, Lambda handlers |
| `migrations/` | SQL schema (source of truth), applied in order and recorded in `schema_migrations` |
| `web/` | Front end: plain HTML/CSS/JS modules, PWA manifest and icons. `web/fonts/` holds Barlow Condensed under its own licence (SIL OFL, `OFL.txt`) |
| `tests/` | pytest suite against real PostgreSQL |
| `docs/decisions/` | Decision records (ADRs): why the app is built this way |
| `CLAUDE.md`, `.claude/` | Context and an ADR reminder hook for Claude Code |
| `infra/bootstrap/` | One-time Terraform: state bucket, ECR repo, GitHub deploy role |
| `infra/app/` | Terraform for the app: VPC, Aurora, Lambda, API Gateway, Cognito, budget |
| `.github/workflows/` | `ci.yml` (tests, terraform fmt/validate, scanners), `plan.yml` (read-only plan on PRs), `image.yml` (builds the Lambda image on PRs), `deploy.yml` (ship to AWS) |
| `Dockerfile` / `docker-compose.yml` | Local run with uvicorn and Postgres |
| `Dockerfile.lambda` | The Lambda image (arm64) |

## Run locally

```bash
docker compose up --build        # http://localhost:8000, no sign-in (AUTH_MODE=dev)
```

Without Docker (Python 3.15, PostgreSQL 13+):

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql://klift:klift@localhost:5432/klift
python -m app.migrate && uvicorn app.main:app --reload
```

Tests (they drop and recreate the `public` schema of the test database):

```bash
createdb klift_test
TEST_DATABASE_URL=postgresql://klift:klift@localhost:5432/klift_test pytest -q
```

## Deploy to AWS

You need Terraform ≥ 1.10, the AWS CLI with admin credentials for the first step, and a GitHub repo.

**1. Push the code to GitHub**

The repo is `jmmn96/klift`, private, on GitHub Free. `.gitignore` keeps Terraform state,
`*.tfvars` and `backend.hcl` out of git; check with `git status --ignored` before committing.

```bash
cd ~/Documents/klift
git push -u origin main
```

Until step 3 is done, a push to `main` runs the tests and then stops at the AWS sign-in.

**2. Bootstrap (once, from your laptop)**

```bash
cd infra/bootstrap
cp terraform.tfvars.example terraform.tfvars   # check github_subject_prefix (command in the file)
terraform init && terraform apply
terraform output                                # state_bucket, ecr_repository_url, deploy_role_arn, plan_role_arn
```

If your account already has the GitHub OIDC provider, set `create_github_oidc_provider = false`.
Expect 21 resources to add, or 20 without the provider.
The deploy role trusts only runs of `deploy.yml` on `deploy_branch` (default `main`) of the repo in
`github_subject_prefix`, which holds GitHub's permanent owner and repo IDs (ADR 0010, 0018).
The plan role trusts pull-request runs of `plan.yml` in the same repo and can only read (ADR 0009).
The bootstrap state stays in `infra/bootstrap/terraform.tfstate`. Keep it safe, or move it into
the new bucket: add a `backend "s3" {}` block and run `terraform init -migrate-state`.

**3. Configure GitHub**

Settings → Secrets and variables → Actions. The repo is public and so are its Actions logs, so
your email goes in a **secret** (masked in logs). Everything else is a **variable**:

| Name | Kind | Value |
|---|---|---|
| `ADMIN_EMAIL` | secret | your email |
| `AWS_DEPLOY_ROLE_ARN` | variable | bootstrap output `deploy_role_arn` |
| `AWS_PLAN_ROLE_ARN` | variable | bootstrap output `plan_role_arn` (until set, PRs skip the plan) |
| `TF_STATE_BUCKET` | variable | bootstrap output `state_bucket` |
| `APPLE_SIGN_IN` | variable | `true` offers Sign in with Apple. Only after the steps in [Sign in with Apple](#sign-in-with-apple) |
| `DOMAIN_NAME` | variable | optional, e.g. `lift.example.com` |
| `ROUTE53_ZONE_ID` | variable | optional, required with `DOMAIN_NAME` |

GitHub signs in to AWS with OIDC: no AWS keys are stored. A ruleset protects `main` (ADR 0009):
every change arrives through a pull request whose `test`, `terraform`, `scan` and `image` checks
pass, with no direct or force pushes. Pull requests from this repo's branches also run a read-only
`terraform plan`. Every merge to `main` deploys.

**4. Merge a pull request into `main`**

`deploy.yml` then runs:

1. Tests, Terraform fmt and validate.
2. Builds the arm64 Lambda image and pushes it to ECR, tagged with the git SHA.
3. `terraform plan` and `terraform apply` on `infra/app`. The first run creates everything,
   which takes about 15 minutes because of Aurora.
4. Updates `klift-migrate`, reads the master password from its RDS-managed secret and passes
   it in the invoke payload (ADR 0007). If the migrations fail, the deploy stops and the old
   API version keeps running.
5. Rolls out `klift-api`, then runs smoke tests: `/healthz`, `/api/v1/config`, an unsigned
   `/readyz` (must be 403), a SigV4-signed `/readyz` (must be 200), and `/api/v1/me` without a
   token (must be 401).

**5. Sign in**

Terraform makes no users (ADR 0062). Add yourself, and later anyone else, with admin credentials:

```bash
aws cognito-idp admin-create-user --user-pool-id "$(terraform -chdir=infra/app output -raw user_pool_id)" --username you@example.com \
  --user-attributes Name=email,Value=you@example.com Name=email_verified,Value=true --desired-delivery-mediums EMAIL
```

Cognito emails a temporary password. Open the `app_url` from the deploy log, sign in and
set a new password. On iPhone: Safari → Share → Add to Home Screen. AWS also emails a link to
confirm the `klift-alerts` subscription: click it, or the "database awake" alarm cannot reach you.

### Sign in with Apple

Off by default (ADR 0063). With it on, **anyone with an Apple Account can sign up**: finish #97 first.

**At Apple** (developer.apple.com, Certificates, Identifiers & Profiles):

1. App ID of the iPhone app: turn on Sign in with Apple.
2. A new **Services ID** with Sign in with Apple. Domain: `<domain>.auth.<region>.amazoncognito.com`, the host of the `cognito_sign_in_url` output. Return URL: `https://<that host>/oauth2/idpresponse`.
3. A new **key** with Sign in with Apple. It downloads once: keep it in a password manager.

**Try it in a throwaway user pool first.** AWS doesn't say whether a new Apple user gets in while self sign-up is off. Add the throwaway host and return URL to the Services ID too.

```bash
POOL=$(aws cognito-idp create-user-pool --pool-name apple-test --admin-create-user-config AllowAdminCreateUserOnly=true \
  --username-attributes email --query UserPool.Id --output text)
aws cognito-idp create-user-pool-domain --user-pool-id $POOL --domain klift-apple-test-$RANDOM   # note the name
infra/apple-sign-in.sh $POOL <Services ID> <team id> <key id> AuthKey_XXXX.p8
aws cognito-idp create-user-pool-client --user-pool-id $POOL --client-name test --supported-identity-providers SignInWithApple \
  --allowed-o-auth-flows-user-pool-client --allowed-o-auth-flows code --allowed-o-auth-scopes openid email aws.cognito.signin.user.admin \
  --callback-urls http://localhost:8000/ --query UserPoolClient.ClientId --output text
# Open https://<name>.auth.<region>.amazoncognito.com/login?client_id=<id>&response_type=code&redirect_uri=http://localhost:8000/
aws cognito-idp list-users --user-pool-id $POOL    # someone here = it works
```

Delete the domain and the pool afterwards (`delete-user-pool-domain`, `delete-user-pool`), and take their address off the Services ID.

**Then for real:** `infra/apple-sign-in.sh` with the `user_pool_id` output, set the variable `APPLE_SIGN_IN` to `true`, and run `deploy` again. Order matters: Cognito refuses the clients while it doesn't know Apple.
Check that signing in with email still works, and that "Delete my account" works for an Apple account.

### Operations

- **Try deleting an account** after a change to it: add a throwaway user (step 5), sign in, log something, then Settings, "Delete my account". `aws cognito-idp list-users` must not show it any more.

- **Logs**: `aws logs tail /aws/lambda/klift-api --follow`
- **Roll back**: re-run an older successful `deploy` run, or `aws lambda update-function-code --function-name klift-api --image-uri <ecr>/klift:<older-sha>`. Migrations must only add things (new columns or tables) so that older code still runs. Not to a version from before PR #98: it would show an empty log (ADR 0039).
- **Run migrations by hand**: put `{"db_password": "<from the secret>"}` in a 0600 file, then
  `aws lambda invoke --function-name klift-migrate --payload fileb://p.json out.json`, and delete the file.
  The secret ARN is the `db_master_secret_arn` output.
- **Change Terraform locally**: `cd infra/app && cp backend.hcl.example backend.hcl` (set the bucket), then `terraform init -backend-config=backend.hcl` and `terraform plan -var image_tag=<live sha> -var admin_email=<you>`.
- **Tear down**: set `deletion_protection = false` on the Aurora cluster and `deletion_protection = "INACTIVE"` on the user pool, apply, then `terraform destroy`. A final DB snapshot is kept. Then destroy `infra/bootstrap`. Empty the ECR repo and the state bucket first.

### More people at once

A new AWS account lets Lambda answer 10 requests at the same time, in all functions together. Opening the web app takes about 20, so with
two accounts some requests were already refused (ADR 0079). Ask AWS for more, once per account; it is free, and the answer can take a day or more:

```bash
aws service-quotas request-service-quota-increase --service-code lambda --quota-code L-B99A9384 --desired-value 1000
aws lambda get-account-settings --query AccountLimit.ConcurrentExecutions   # what it is now
```

### Request log

The API writes one line of JSON per request (`app/request_log.py`, ADR 0045):

```json
{"event":"request","method":"GET","route":"/api/v1/bootstrap","status":200,"ms":812.4,"bytes":2082927,"cold":true,"db_connects":1,"db_connect_ms":41.2,"request_id":"…"}
```

| Field | |
|---|---|
| `route` | The pattern, such as `/api/v1/entries/{entry_id}`. `static` is a file of the web app, `unknown` an address that doesn't exist |
| `status`, `ms`, `bytes` | The answer, how long it took in the app, and its size. Lambda sends 6 MB at most |
| `cold` | The first request of a new copy of the function. The start itself is not in `ms`; it is `Init Duration` in Lambda's `REPORT` line |
| `db_connects`, `db_connect_ms` | Connections made to the database, and the time that took together. Left out when there were none. Over 2,000 ms the database was waking; without `db_connects` it didn't wake in time (503) |
| `error` | The kind of an unexpected fault. The details are in the other lines with the same `request_id` |

Requests that API Gateway or Lambda refuses never reach the app, so they are only in AWS's own metrics. Never add an id, an address or a value of a user.

In CloudWatch, Logs Insights, on `/aws/lambda/klift-api`:

```
filter event = "request" | stats count(*) as requests, pct(ms, 95) as p95, max(ms) as slowest, sum(status >= 500) as faults by route | sort requests desc
filter event = "request" and db_connect_ms > 2000 | fields @timestamp, route, status, db_connect_ms | sort @timestamp desc
```

Patterns for metric filters, tested with `aws logs test-metric-filter`:

| Counts | Pattern |
|---|---|
| Faults in the app | `{ $.event = "request" && $.status = 500 }` |
| The database didn't wake in time | `{ $.event = "request" && $.status = 503 && $.db_connect_ms > 0 }` |
| The database woke, and someone waited | `{ $.event = "request" && $.db_connects > 0 && $.db_connect_ms > 2000 }` |

### Restore the database

**Not rehearsed yet (#97).** Written from the AWS CLI's own help, so read each step before you run it. Aurora keeps 7 days (ADR 0013), and
a restore always makes a *new* cluster: the live one is untouched until step 4. Needs your own admin sign-in: the pipeline may not
do this (ADR 0018). First check `aws sts get-caller-identity --profile klift`.

1. **Pick the moment**, in UTC, just before things went wrong. Tell users to stop logging: what they add after it has to be copied by hand.
2. **Restore into a new cluster**, with the settings of `infra/app/database.tf`. A cluster has no compute of its own, so add an instance:

   ```sh
   export AWS_PROFILE=klift AWS_REGION=eu-north-1
   SG=$(aws rds describe-db-clusters --db-cluster-identifier klift --query 'DBClusters[0].VpcSecurityGroups[0].VpcSecurityGroupId' --output text)
   aws rds restore-db-cluster-to-point-in-time --source-db-cluster-identifier klift --db-cluster-identifier klift-restored \
     --restore-to-time 2026-12-23T09:30:00Z --db-subnet-group-name klift --vpc-security-group-ids "$SG" \
     --enable-iam-database-authentication --deletion-protection --copy-tags-to-snapshot \
     --serverless-v2-scaling-configuration MinCapacity=0,MaxCapacity=2,SecondsUntilAutoPause=300
   aws rds create-db-instance --db-instance-identifier klift-restored-1 --db-cluster-identifier klift-restored \
     --engine aurora-postgresql --db-instance-class db.serverless --no-publicly-accessible
   aws rds wait db-instance-available --db-instance-identifier klift-restored-1
   ```
3. **Look before you switch.** If only some rows are lost, copy those back and stop here. The database has no way in from outside the VPC, so
   that takes a one-off run of `klift-migrate` or a temporary bastion.
4. **Switch by name.** The endpoint follows the name, so the API needs no new address. Klift is down in between:

   ```sh
   aws rds modify-db-instance --db-instance-identifier klift-1 --new-db-instance-identifier klift-old-1 --apply-immediately
   aws rds modify-db-cluster --db-cluster-identifier klift --new-db-cluster-identifier klift-old --apply-immediately
   # wait until both show the new name, then:
   aws rds modify-db-instance --db-instance-identifier klift-restored-1 --new-db-instance-identifier klift-1 --apply-immediately
   aws rds modify-db-cluster --db-cluster-identifier klift-restored --new-db-cluster-identifier klift --apply-immediately
   aws rds modify-db-cluster --db-cluster-identifier klift --manage-master-user-password --apply-immediately
   ```
5. **Run `terraform plan` locally, read it, then run the `deploy` workflow.** The API can't sign in until then: its permission names the
   old cluster's resource id, and `klift-migrate` needs the new master secret. The plan must not replace or delete the cluster.
6. **Check** that you can sign in, that the last lift from before the moment is there, and that a new lift saves.

To go back before step 5, swap the names again. Keep `klift-old` until you are sure; it costs storage only while it is paused. Rows that a
user deleted themselves (ADR 0041) come back with a restore: delete them again.

### Security notes

- The API connects to Postgres as `klift_app`, which can read and write data but cannot change
  the schema. It signs in with a short-lived IAM token and holds no password.
- Every query filters on the user id from the access token, and `tests/test_isolation.py` calls every route as another user. Each
  transaction also tells Postgres who is asking (`app.user_id`), and row-level security shows and accepts only that user's rows. Not set
  means no rows (ADR 0039).
- The master password exists only in an RDS-managed Secrets Manager secret that RDS rotates.
  It is not in Terraform state or any Lambda environment. The pipeline reads it on each deploy
  and hands it to `klift-migrate` in the invoke payload (ADR 0007).
- Cognito self sign-up with email is off: an administrator adds people. With `APPLE_SIGN_IN` on, anyone with an Apple Account can sign up (ADR 0063). TOTP MFA is available. Turn it on for your account.
- The GitHub deploy role works only for `deploy.yml` runs on `main` of your repo. Its
  permissions are limited to eu-north-1, to Lambda functions named `klift-*`, and to RDS-managed secrets.
  In IAM it manages only the `klift-api` and `klift-migrate` roles, and only while they carry the
  `klift-app-boundary` permissions boundary, so it cannot make itself an admin (ADR 0010).
  It is denied what a deploy never does: deleting the database or its backups, acting as the
  user in Cognito, function URLs, and internet or NAT gateways. Those need the bootstrap admin (ADR 0018).
- What the pipeline runs is pinned: actions to commit SHAs, Python packages to hashes, base images
  to digests. Dependabot proposes updates weekly once a version is 7 days old. CI runs zizmor,
  pip-audit and Checkov (skips and reasons in `.checkov.yaml`) on every PR and before each deploy.
- `/readyz` checks the database, so in AWS it accepts only SigV4-signed calls (the deploy role).
- The API accepts only access tokens; a Cognito ID token gets 401. Sign-out revokes the refresh
  token at Cognito before it calls `/logout`, which alone leaves tokens valid (ADR 0017).
- Pages send a strict CSP, HSTS, `Cross-Origin-Opener-Policy` and a `Permissions-Policy`. API
  responses carry `Cache-Control: no-store`. Swagger UI (`/api/docs`) exists only in local dev.
- API Gateway is throttled to 50 requests a second (burst 100) to cap the cost of abuse (ADR 0079).
- CloudTrail records who changed what in the AWS account, for a year. A deploy cannot stop it or read it (ADR 0079).

## Configuration (environment variables)

| Variable | Default | Notes |
|---|---|---|
| `DATABASE_URL` | – | Full URL. Takes priority over `DB_*` |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_SSLMODE` | –, 5432, klift, klift, –, require | Used when `DATABASE_URL` is empty. The password is URL-escaped for you |
| `DB_IAM_AUTH` | false | Sign in with an RDS IAM token (needs boto3, which is in the Lambda image) |
| `DB_POOL` | queue | `null` = one connection per request (Lambda; lets Aurora pause) |
| `DB_WAKE_S` | 22 | How long a request waits for a paused Aurora before it answers 503 with `Retry-After` |
| `APP_DB_ROLE` | – | Migrate only: create and grant this least-privilege login role |
| `AUTH_MODE` | dev | `dev` = one fixed user, local only. `oidc` = Bearer JWT required |
| `REQUIRE_CONSENT` | true with `oidc`, false in dev | Nothing is stored for an account that has not agreed to the privacy notice (ADR 0043) |
| `OIDC_ISSUER`, `OIDC_CLIENT_ID` | – | Cognito user pool issuer URL and app client id |
| `OIDC_AUTHORIZE_URL`, `OIDC_TOKEN_URL`, `OIDC_REVOKE_URL`, `OIDC_LOGOUT_URL` | from discovery | Cognito hosted UI endpoints. Sign-out revokes the refresh token at `OIDC_REVOKE_URL` |
| `DELETE_CLIENT_ID`, `DELETE_USER_URL` | – | Cognito client and address for deleting your own sign-in (ADR 0062). Without both, the apps delete the data only |
| `OIDC_JWKS_JSON` | – | Static signing keys (no network needed). Otherwise fetched from the issuer |
| `OIDC_SCOPE` | openid email | |
| `CORS_ORIGINS` | – | other web origins that may call the API; a native app needs none |

## iPhone

- **Now**: Safari → Share → Add to Home Screen. It opens full screen with its own icon.
- **Native app**: SwiftUI, in its own repo, [`klift-ios`](https://github.com/jmmn96/klift-ios) (ADR 0026). It is getting every
  feature of the web app (ADR 0029). It calls the same `/api/v1` with a Cognito access token from
  `ASWebAuthenticationSession` (PKCE), and Cognito returns to `klift://auth`.

## API (`/api/v1`, Bearer access token)

| Method | Path | |
|---|---|---|
| GET | `/config` | Public. How to sign in |
| GET | `/bootstrap` | Everything for first load in one call |
| GET | `/me` | Current user |
| GET, POST | `/exercises` | Catalogue + your custom exercises |
| DELETE | `/exercises/{id}` | Your custom exercise, if no lift or routine uses it |
| PUT | `/exercises/{id}/muscles` | Primary and secondary muscles of your custom exercise |
| GET, PUT | `/settings` | Your settings: `body_type` (`male` or `female`), `rest_s` (default rest, 0–900 s), and `exercise_rest` (read only). PUT changes only the fields sent |
| PUT | `/exercises/{id}/rest` | Your rest time for one exercise (`rest_s` 0–900, 0 = no timer; `null` = use the default) |
| GET | `/exercises/{id}/records` | Rep maxes and top set per session |
| GET, POST | `/sessions` | Training sessions (`from`, `to`, `limit`); POST with `start: true` sets the start time |
| GET, PUT, DELETE | `/sessions/{id}` | GET includes its lifts and WOD results; PUT with a new date moves them; DELETE removes them |
| GET, POST | `/routines` | Your routines: a name and `items` in order, each an `exercise_id` with `sets` or a `wod_id` |
| PUT, DELETE | `/routines/{id}` | PUT replaces the whole routine. Neither changes a session |
| GET, PUT | `/profile` | How much help you want and what to plan around; `null` = not asked yet |
| GET, POST | `/runs` | Runs (`from`, `to`, `limit`). A run with a `source` and `external_id` that is there already comes back with 200 |
| PUT, DELETE | `/runs/{id}` | |
| GET | `/runs/predictions` | Race times the runs of the six weeks up to `on` point to, next to the goal, and the same for each of the last twelve weeks. Saves nothing |
| GET | `/activities` | Pilates, yoga, functional fitness and others (`from`, `to`, `limit`) |
| PUT, DELETE | `/activities/{id}` | Makes or replaces one: the app makes the id |
| GET, POST | `/planned` | The schedule (`from`, `to`). A planned run can have `steps` |
| PUT, DELETE | `/planned/{id}` | |
| PUT | `/gym-week` | The gym days that repeat every week, each with a routine you have or a new one, all or nothing. `/bootstrap` has them as `gym_week`. One date that is different is a `/planned` row with `weekly_on` |
| GET | `/races` | Races per city that someone can enter (`app/races.py`), and lists of races to complete (`app/race_lists.py`), the same for everybody. Doesn't touch the database |
| GET | `/plan/runs` | Proposed runs from `start` on, with paces when there is a goal time or enough runs. Saves nothing |
| GET | `/plan/goal` | The paces for a plan from `start` on, what they and the distances are based on, and if the goal time is within reach |
| POST | `/planned/batch` | Save an accepted proposal, all or nothing. `replace_from` clears what Klift planned from that day and isn't done |
| GET, POST | `/entries` | Lift entries (`from`, `to`, `exercise_id`, `limit`). Send `session_id`, or `performed_on` for that day's latest session |
| GET, PUT, DELETE | `/entries/{id}` | |
| GET, POST | `/wods` | Benchmarks + your named WODs |
| PUT | `/wods/{id}/muscles` | Primary and secondary muscles of your own WOD |
| GET | `/wods/{id}/best` | Best result per scale |
| GET, POST | `/wod-results` | Same `session_id` / `performed_on` rule as entries |
| PUT, DELETE | `/wod-results/{id}` | |
| GET | `/bodyweight` | |
| PUT, DELETE | `/bodyweight/{date}` | One weigh-in per day |
| GET | `/export/lifts.csv` | All lift sets |
| GET | `/export/all.json` | Everything stored about you, in one file |
| PUT | `/consent` | Agree to the privacy notice. A new account can store nothing before that (403) |
| DELETE | `/me/data` | Deletes everything stored about you, all or nothing. The sign-in stays |
| DELETE | `/me` | The same, and refuses every sign-in from before now (401). The app then deletes the sign-in at Cognito (ADR 0062) |
| POST | `/import/lifts.csv` | Add lifts from a CSV body (`Content-Type: text/csv`; `dry_run`, `create_missing`) |
| DELETE | `/imports/{id}` | Undo one import |

While the database wakes, a request can get a 503 with `Retry-After`: nothing was read or saved, so send it again. A deploy waits up to two minutes for it.
A value that can't be stored gives 422. An account that is full (`app/limits.py`, far above real use) gives 409 for new rows.

Local dev (`AUTH_MODE=dev`) also serves Swagger UI at `/api/docs`; AWS does not (ADR 0017).

Health: `/healthz` (process) and `/readyz` (database). In AWS, `/readyz` needs an IAM-signed
request; unsigned calls get 403 from API Gateway.

## What has been verified

- 58 tests pass against PostgreSQL 16 (Python 3.15). They cover the API, user isolation, token
  checks (with remote and static keys), the least-privilege app role, the Lambda handler (API,
  static files, migrations, the password payload), connections with an IAM token, that
  unauthenticated calls never open a database connection, and the CSV import (parsing, errors,
  round trip of an export, duplicates, unknown exercises, undo), and sessions (life cycle, which
  session a lift joins, privacy, the repair step in migrations, CSV session columns).
- `terraform validate` passes for both stacks (AWS provider 6.75), and `actionlint` passes for
  both workflows.
- The UI was checked in a 390 px phone viewport with no console errors (headless Chromium:
  start a session, add lifts, Details, add a WOD, finish, History, edit, delete).
- Not run yet: `terraform plan`, the Lambda image build, and a real AWS deploy. CI runs
  `terraform validate` on every pull request.

## Importing lifts from CSV

Settings → **Import lifts (CSV)**. Choose a file; Klift checks it and shows what it will add before
anything is saved. ADR 0015 has the reasons behind these rules.

The format is the export's, so an export imports as it is. One row per set, a header row, columns
in any order (names are not case-sensitive). Comma, semicolon or tab separated, UTF-8.

| Column | Required | Values |
|---|---|---|
| `date` | yes | `YYYY-MM-DD`, not in the future |
| `exercise` | yes | A Klift exercise name or alias, or one of your own; case and spacing don't matter |
| `weight_kg` | yes | 0–1000 kg, `.` or `,` for decimals, rounded to 0.01. Dumbbells per hand, kettlebells per bell, 0 for bodyweight |
| `reps` | yes | Whole number, 1–1000 |
| `set` | no | Set number. When it doesn't go up, a new lift starts |
| `rpe` | no | 1–10, rounded to 0.1 |
| `side` | no | `L`, `R` or empty |
| `warmup` | no | `y`, `yes`, `true`, `1` or `x` for a warm-up set; empty or `n` otherwise |
| `notes` | no | Notes for the lift. Different notes on one lift's rows are joined with `; ` |
| `session` | no | Session title, up to 120 characters |
| `session_start`, `session_end` | no | ISO 8601 time **with a UTC offset**, e.g. `2026-12-18T12:18+00:00`. A time without one is refused |

```csv
date,exercise,set,weight_kg,reps,rpe,side,warmup,notes
2025-03-04,Snatch,1,40,3,,,y,"Felt fast, good turnover"
2025-03-04,Snatch,2,70,1,8.5,,,
2025-03-06,DB curl,1,12,10,,L,,
```

- Rows become lifts in file order: a new lift starts when the date, the exercise or the session
  changes, or when `set` does not go up. One lift holds at most 60 sets.
- Lifts go into sessions by date, `session`, `session_start` and `session_end`; without those
  columns, one session per date. Each import makes its own sessions (ADR 0016).
- One wrong row stops the whole import. The preview lists every wrong row with its column.
- A lift already in your log (same date, exercise and sets) is skipped, so importing the same
  file twice adds nothing.
- Unknown exercise names are refused unless you tick "Create the missing exercises": they then
  become custom exercises in the category *Imported*, with equipment *other* and no muscles yet.
- Undo removes every lift the import added (even ones edited since) and the exercises it created,
  unless you have logged other lifts with them since. Sessions it made, or left empty, go too.
- Limits: 2 MB and 20,000 sets per file. Split bigger files.

## Dependencies

The `requirements*.txt` files are generated locks with hashes: edit the `.in` file, then
regenerate on Linux (some packages differ by platform) and commit both:

```bash
docker run --rm -v "$PWD":/src -w /src python:3.15-slim sh -c 'pip install -q pip-tools==7.7.0 && \
  for f in requirements requirements-lambda requirements-dev requirements-ci; do \
    pip-compile -q --generate-hashes --allow-unsafe --strip-extras --no-emit-index-url \
      --output-file "$f.txt" "$f.in"; done'
```

Checkov has its own lock, made with uv. It holds back packages with known vulnerabilities, and
`checkov-overrides.txt` replaces those with safe versions, which pip-compile can't do:

```bash
docker run --rm -v "$PWD":/src -w /src python:3.15-slim sh -c 'pip install -q uv==0.14.0 && \
  uv pip compile -q --python-version 3.15 --generate-hashes --override checkov-overrides.txt \
    --output-file requirements-checkov.txt requirements-checkov.in'
```

Use the Python version of the Dockerfiles (ADR 0020). Order matters: `requirements.txt` first,
because the other files are constrained by it. Prefer versions at least 7 days old (ADR 0018).
Dependabot does this for you each week, except for Checkov's lock: update that one by hand, and remove
an override once Checkov asks for a safe version itself.

## Conventions

- All weights are in kg. Dumbbell weight is per hand. Kettlebell weight is per bell.
- Warm-up sets are kept, but records ignore them.
- Benchmark WOD loads are men's Rx, converted to kg.
- Muscle work counts working sets of lifts: primary muscle +1 per set, secondary +0.5, a set on
  one side (L or R) counts half, warm-ups don't count (ADR 0014). A WOD counts as 3 to 6 sets
  (ADR 0048), a run as up to 4 for the legs (ADR 0051).

## Licence

Copyright (c) 2026 Jose. All rights reserved. The code is public to read; see [LICENSE](LICENSE).
One folder has its own licence: `web/fonts/` (SIL OFL).
