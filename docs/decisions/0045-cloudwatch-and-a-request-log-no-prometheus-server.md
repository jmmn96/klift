# 0045. Watch Klift with CloudWatch, PromQL and one log line per request; no Prometheus server

- **Status:** Proposed (the request log is live; metrics, alarms and dashboards follow in #111)
- **Date:** 2026-12-24
- **Related:** issue #111, #97; ADR 0001 (the database pauses), ADR 0008 (nothing may keep it awake), ADR 0043 (what the logs may hold)

## Context

Only one alarm existed, for a database that never pauses. Before other people use Klift, faults, refused requests and slow answers must be
seen. The owner knows Prometheus and would like to use it. Three things stand in the way:

- Prometheus asks a running server for its numbers. Lambda has none between requests.
- The function has no way out of the VPC (ADR 0001), so it can't push numbers to anyone either. Lambda itself carries its log lines out.
- An exporter that queries Aurora keeps it awake: about $51 a month (0.5 ACU × $0.14 × 730 h).

## Decision

- **AWS's own metrics** (Lambda, API Gateway, Aurora, Cognito) stay in CloudWatch and are queried with **PromQL**, through its basic level of
  OpenTelemetry enrichment, which is free since November 2026. Grafana can read the same address, from Docker on a laptop.
- **What the app knows** goes into the log as one line of JSON per request (`app/request_log.py`; the fields are in the README). Metric filters
  turn lines into metrics.
- **The app makes no metrics itself.** Terraform decides which ones exist, because each one can cost money.
- **Nothing about a person in the line:** the route as a pattern, never the address, and no user id, text or value. The adapter's own lines, which had the
  full address with ids and dates, are off.
- **Monitoring never touches the database** and never calls `/readyz`.

## Options considered

| Option | For | Against |
|---|---|---|
| CloudWatch with PromQL, and log lines (chosen) | About $0; nothing to run; PromQL and Grafana still | Numbers from the app are ordinary CloudWatch metrics, which PromQL can't read |
| The app writes metrics in its log lines (embedded metric format) | No metric filters | The code would decide what costs money, away from the rest of the infrastructure |
| Amazon Managed Service for Prometheus | Real Prometheus storage, almost free at this size | Something must still send to it: a collector is $0.04 an hour, about $29 a month |
| Our own Prometheus server | Full control | A server to pay for and look after, and still nothing to scrape |
| Grafana Cloud | Ready dashboards, free plan | An outside company gets a role in the AWS account; the privacy notice would have to name it |

## Consequences

- Metric filters and dashboards depend on the names of the fields. Adding one is fine; renaming one breaks them.
- A new route is in the log by itself. A test calls every route and checks that no id, date or text gets in.
- The log has one line per request instead of about eight.
- If the function gets a way out of the VPC, or the database stays awake anyway, sending OpenTelemetry straight to CloudWatch is worth
  another look.
