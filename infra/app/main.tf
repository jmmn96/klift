data "aws_caller_identity" "me" {}
data "aws_availability_zones" "az" { state = "available" }

locals {
  name          = var.name
  account_id    = data.aws_caller_identity.me.account_id
  custom_domain = var.domain_name != ""
  app_url       = local.custom_domain ? "https://${var.domain_name}" : aws_apigatewayv2_api.this.api_endpoint
  app_db_role   = "klift_app" # created by the migrate function; signs in with IAM, no password
}

# --- Network: two private subnets and nothing else ---------------------------------------
# No internet gateway and no NAT gateway (a NAT costs more than the rest of this stack).
# Lambda reaches Aurora inside the VPC. It needs nothing on the internet: the Cognito
# signing keys are passed in as an environment variable and IAM DB tokens are signed locally.
resource "aws_vpc" "this" {
  cidr_block           = "10.40.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true
  tags                 = { Name = local.name }
}

resource "aws_subnet" "private" {
  count             = 2 # Aurora needs subnets in two AZs
  vpc_id            = aws_vpc.this.id
  cidr_block        = cidrsubnet(aws_vpc.this.cidr_block, 8, count.index)
  availability_zone = data.aws_availability_zones.az.names[count.index]
  tags              = { Name = "${local.name}-private-${count.index}" }
}

resource "aws_security_group" "lambda" {
  name        = "${local.name}-lambda"
  description = "Klift Lambda functions"
  vpc_id      = aws_vpc.this.id
}

resource "aws_security_group" "db" {
  name        = "${local.name}-db"
  description = "Klift Aurora cluster"
  vpc_id      = aws_vpc.this.id
}

resource "aws_vpc_security_group_egress_rule" "lambda_to_db" {
  description                  = "Postgres to Aurora, the only traffic out"
  security_group_id            = aws_security_group.lambda.id
  referenced_security_group_id = aws_security_group.db.id
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
}

resource "aws_vpc_security_group_ingress_rule" "db_from_lambda" {
  description                  = "Postgres from the Klift Lambda functions only"
  security_group_id            = aws_security_group.db.id
  referenced_security_group_id = aws_security_group.lambda.id
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
}
