# Account-wide alert, so any surprise cost shows up, not only this app's.
resource "aws_budgets_budget" "monthly" {
  name         = "${local.name}-monthly"
  budget_type  = "COST"
  limit_amount = tostring(var.monthly_budget_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = [var.admin_email]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.admin_email]
  }
}

# Early warning, free tier: the database should pause after db_auto_pause_seconds idle. If its
# capacity never drops to 0 for 6 hours in a row, something keeps it awake (about $1.50 a day
# at 0.5 ACU). The budget above only notices after the money is spent.
resource "aws_sns_topic" "alerts" {
  name = "${local.name}-alerts"
}

resource "aws_sns_topic_subscription" "alerts_email" {
  topic_arn = aws_sns_topic.alerts.arn
  protocol  = "email"
  endpoint  = var.admin_email # AWS emails a confirmation link; click it once
}

resource "aws_cloudwatch_metric_alarm" "db_awake" {
  alarm_name          = "${local.name}-db-awake-6h"
  alarm_description   = "Aurora has not paused for 6 hours. Find what keeps connecting (logs, /readyz, a stuck client)."
  namespace           = "AWS/RDS"
  metric_name         = "ServerlessDatabaseCapacity"
  dimensions          = { DBInstanceIdentifier = aws_rds_cluster_instance.db.identifier }
  statistic           = "Minimum" # minimum > 0 over an hour = it never paused in that hour
  period              = 3600
  evaluation_periods  = 6
  comparison_operator = "GreaterThanThreshold"
  threshold           = 0
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
  ok_actions          = [aws_sns_topic.alerts.arn]
}
