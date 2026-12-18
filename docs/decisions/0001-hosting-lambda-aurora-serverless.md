# 0001. Host on Lambda + Aurora Serverless v2 at 0 ACU, not EKS

- **Status:** Accepted
- **Date:** 2026-12-16
- **Related:** `infra/app/`, ADR 0002, ADR 0003

## Context

Klift has one user (Jose) who logs a few sessions a week. The first plan was EKS with a
managed database. Cost now matters more than using Kubernetes. Prices as of December 2026,
eu-west-2, approximate:

- EKS control plane: $0.10/hour, about $73/month before any node, load balancer, NAT gateway or database.
- ECS Fargate + ALB + RDS: about $40/month, and the ALB alone is most of it.
- RDS db.t4g.micro, always on: about $13/month plus storage.
- Aurora Serverless v2 with a minimum of 0 ACU: no compute charge while paused. About $0.12
  per ACU-hour while awake (US East price; London is slightly higher), plus about $0.10 per GB-month of storage.

## Decision

- The API and the web app run in one Lambda function (container image, arm64, FastAPI
  through Mangum) behind an API Gateway HTTP API.
- The database is Aurora Serverless v2, PostgreSQL 16, with `min_capacity = 0` and
  auto-pause after 300 seconds idle, in two private subnets.
- There is no NAT gateway, no load balancer, no public IP and no internet route from the VPC.
- Expected cost: about $2–5 a month. A budget alert fires at $10.

## Options considered

| Option | For | Against |
|---|---|---|
| **Lambda + Aurora Serverless v2 (0 ACU)** | Cheapest managed option; nothing runs while idle | First request after a pause waits up to ~15 s; Lambda cold starts |
| Lambda + RDS db.t4g.micro | No database wake-up delay | About $13/month even when unused |
| ECS Fargate + ALB + RDS | Conventional container hosting | About $40/month, mostly the ALB |
| EKS + RDS | Kubernetes experience for the CV | About $150/month for one user |
| One EC2 instance with Postgres on it | About $8/month | The database is no longer managed: backups and patching are on us |

## Consequences

- The first load after 5 idle minutes can take up to ~15 s. The app retries the database
  connection (`DB_CONNECT_RETRIES`) and shows "Waking the database".
- Lambda uses no connection pool (`DB_POOL=null`), so idle connections cannot stop Aurora pausing.
- First load is a single `/api/v1/bootstrap` call, so you get one cold start, not six.
- The functions cannot reach the internet. Anything that needs an external API later needs
  a VPC endpoint (about $7/month per AZ) or a NAT gateway (more). See ADR 0002 for how
  sign-in works without it.
- `Dockerfile` and `docker-compose.yml` still run the same app as an ordinary container, so
  moving to ECS or EKS later needs no code changes.
- Revisit if the wake-up delay gets annoying in daily use: switch to RDS db.t4g.micro, or
  raise `db_auto_pause_seconds`.
