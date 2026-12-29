output "app_url" {
  value = local.app_url
}

output "api_function_name" {
  value = aws_lambda_function.api.function_name
}

output "migrate_function_name" {
  value = aws_lambda_function.migrate.function_name
}

output "cognito_sign_in_url" {
  value = "${local.cognito_base}/login?client_id=${aws_cognito_user_pool_client.web.id}&response_type=code&scope=openid+email&redirect_uri=${local.app_url}/"
}

output "user_pool_id" {
  value = aws_cognito_user_pool.this.id
}

output "db_endpoint" {
  value = aws_rds_cluster.db.endpoint
}

output "db_engine_version" {
  value = aws_rds_cluster.db.engine_version
}

output "db_master_secret_arn" {
  description = "RDS-managed secret holding the master password. The ARN only: the value never enters state."
  value       = aws_rds_cluster.db.master_user_secret[0].secret_arn
}
