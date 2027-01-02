# HTTP API in front of the API function. The function serves the web app and /api/v1.
resource "aws_apigatewayv2_api" "this" {
  name          = local.name
  protocol_type = "HTTP"
}

resource "aws_apigatewayv2_integration" "api" {
  api_id                 = aws_apigatewayv2_api.this.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.api.invoke_arn
  payload_format_version = "2.0"
  timeout_milliseconds   = 30000
}

resource "aws_apigatewayv2_route" "default" {
  api_id    = aws_apigatewayv2_api.this.id
  route_key = "$default"
  target    = "integrations/${aws_apigatewayv2_integration.api.id}"
}

# /readyz opens a database connection, so any caller can wake a paused Aurora. Only signed
# (SigV4) calls get through: the deploy role's smoke test. Everyone else gets 403 from API
# Gateway before Lambda runs (ADR 0008). Local runs still serve /readyz without auth.
resource "aws_apigatewayv2_route" "readyz" {
  api_id             = aws_apigatewayv2_api.this.id
  route_key          = "ANY /readyz" # ANY: HEAD /readyz would otherwise fall through to $default
  target             = "integrations/${aws_apigatewayv2_integration.api.id}"
  authorization_type = "AWS_IAM"
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.this.id
  name        = "$default"
  auto_deploy = true

  # Caps cost if the URL is abused. Opening the web app for the first time is about 20 requests at once, so this is room for five people in the same
  # second (ADR 0079). Lambda's own limit has to be higher than what this lets through: see "More people at once" in the README.
  default_route_settings {
    throttling_burst_limit = 100
    throttling_rate_limit  = 50
  }
}

resource "aws_lambda_permission" "apigw" {
  statement_id  = "AllowHttpApi"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.api.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.this.execution_arn}/*/*"
}

# --- Optional custom domain ---------------------------------------------------------------
resource "aws_acm_certificate" "app" {
  count             = local.custom_domain ? 1 : 0
  domain_name       = var.domain_name
  validation_method = "DNS"
  lifecycle { create_before_destroy = true }
}

resource "aws_route53_record" "cert" {
  for_each = local.custom_domain ? {
    for o in aws_acm_certificate.app[0].domain_validation_options : o.domain_name => o
  } : {}
  zone_id = var.route53_zone_id
  name    = each.value.resource_record_name
  type    = each.value.resource_record_type
  records = [each.value.resource_record_value]
  ttl     = 300
}

resource "aws_acm_certificate_validation" "app" {
  count                   = local.custom_domain ? 1 : 0
  certificate_arn         = aws_acm_certificate.app[0].arn
  validation_record_fqdns = [for r in aws_route53_record.cert : r.fqdn]
}

resource "aws_apigatewayv2_domain_name" "app" {
  count       = local.custom_domain ? 1 : 0
  domain_name = var.domain_name
  domain_name_configuration {
    certificate_arn = aws_acm_certificate_validation.app[0].certificate_arn
    endpoint_type   = "REGIONAL"
    security_policy = "TLS_1_2"
  }
}

resource "aws_apigatewayv2_api_mapping" "app" {
  count       = local.custom_domain ? 1 : 0
  api_id      = aws_apigatewayv2_api.this.id
  domain_name = aws_apigatewayv2_domain_name.app[0].id
  stage       = aws_apigatewayv2_stage.default.id
}

resource "aws_route53_record" "app" {
  count   = local.custom_domain ? 1 : 0
  zone_id = var.route53_zone_id
  name    = var.domain_name
  type    = "A"
  alias {
    name                   = aws_apigatewayv2_domain_name.app[0].domain_name_configuration[0].target_domain_name
    zone_id                = aws_apigatewayv2_domain_name.app[0].domain_name_configuration[0].hosted_zone_id
    evaluate_target_health = false
  }
}
