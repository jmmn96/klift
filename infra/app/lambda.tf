data "aws_ecr_repository" "app" {
  name = var.name # created by infra/bootstrap
}

locals {
  image_uri = "${data.aws_ecr_repository.app.repository_url}:${var.image_tag}"
  functions = toset(["api", "migrate"])

  api_env = {
    AUTH_MODE          = "oidc"
    OIDC_ISSUER        = "https://cognito-idp.${var.region}.amazonaws.com/${aws_cognito_user_pool.this.id}"
    OIDC_CLIENT_ID     = aws_cognito_user_pool_client.web.id
    OIDC_AUTHORIZE_URL = "${local.cognito_base}/oauth2/authorize"
    OIDC_TOKEN_URL     = "${local.cognito_base}/oauth2/token"
    OIDC_LOGOUT_URL    = "${local.cognito_base}/logout"
    OIDC_REVOKE_URL    = "${local.cognito_base}/oauth2/revoke"
    OIDC_JWKS_JSON     = data.http.jwks.response_body
    DELETE_CLIENT_ID   = aws_cognito_user_pool_client.delete.id
    DELETE_USER_URL    = "https://cognito-idp.${var.region}.amazonaws.com/"
    DB_HOST            = aws_rds_cluster.db.endpoint
    DB_NAME            = aws_rds_cluster.db.database_name
    DB_USER            = local.app_db_role
    DB_IAM_AUTH        = "true"
    DB_POOL            = "null"
    DB_SSLMODE         = "require"
  }

  migrate_env = {
    DB_HOST    = aws_rds_cluster.db.endpoint
    DB_NAME    = aws_rds_cluster.db.database_name
    DB_USER    = aws_rds_cluster.db.master_username
    DB_SSLMODE = "require"
    # No DB_PASSWORD: the pipeline reads the RDS-managed secret and passes it in the
    # invoke payload (ADR 0007).
    APP_DB_ROLE = local.app_db_role
  }
}

data "aws_iam_policy_document" "lambda_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "fn" {
  for_each             = local.functions
  name                 = "${local.name}-${each.key}"
  assume_role_policy   = data.aws_iam_policy_document.lambda_trust.json
  permissions_boundary = "arn:aws:iam::${local.account_id}:policy/${var.name}-app-boundary" # from bootstrap (ADR 0010)
}

resource "aws_iam_role_policy_attachment" "vpc" {
  for_each   = local.functions
  role       = aws_iam_role.fn[each.key].name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

# The API signs in to Postgres as klift_app with an IAM token. It holds no DB password.
resource "aws_iam_role_policy" "api_db_connect" {
  name = "rds-iam-connect"
  role = aws_iam_role.fn["api"].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "rds-db:connect"
      Resource = "arn:aws:rds-db:${var.region}:${local.account_id}:dbuser:${aws_rds_cluster.db.cluster_resource_id}/${local.app_db_role}"
    }]
  })
}

resource "aws_cloudwatch_log_group" "fn" {
  for_each          = local.functions
  name              = "/aws/lambda/${local.name}-${each.key}"
  retention_in_days = 14
}

resource "aws_lambda_function" "api" {
  function_name = "${local.name}-api"
  role          = aws_iam_role.fn["api"].arn
  package_type  = "Image"
  image_uri     = local.image_uri
  architectures = ["arm64"]
  memory_size   = 1024 # more memory = more CPU = faster cold starts; still free-tier scale
  timeout       = 29   # API Gateway gives up at 30 s

  vpc_config {
    subnet_ids         = aws_subnet.private[*].id
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment { variables = local.api_env }

  logging_config {
    log_format = "Text"
    log_group  = aws_cloudwatch_log_group.fn["api"].name
  }

  lifecycle {
    ignore_changes = [image_uri] # the pipeline rolls out new code after migrations
  }

  depends_on = [aws_iam_role_policy_attachment.vpc]
}

resource "aws_lambda_function" "migrate" {
  function_name = "${local.name}-migrate"
  role          = aws_iam_role.fn["migrate"].arn
  package_type  = "Image"
  image_uri     = local.image_uri
  architectures = ["arm64"]
  memory_size   = 512
  timeout       = 300

  image_config {
    command = ["app.lambda_handler.migrate"]
  }

  vpc_config {
    subnet_ids         = aws_subnet.private[*].id
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment { variables = local.migrate_env }

  logging_config {
    log_format = "Text"
    log_group  = aws_cloudwatch_log_group.fn["migrate"].name
  }

  lifecycle {
    ignore_changes = [image_uri]
  }

  depends_on = [aws_iam_role_policy_attachment.vpc]
}
