data "aws_caller_identity" "me" {}

locals {
  account_id  = data.aws_caller_identity.me.account_id
  github_host = "token.actions.githubusercontent.com"
  # owner/repo, read from the subject prefix (repo:<owner>@<id>/<repo>@<id>). Workflow refs use names.
  github_repo = replace(trimprefix(var.github_subject_prefix, "repo:"), "/@[0-9]+/", "")
}

# --- Terraform state bucket ------------------------------------------------------------
resource "aws_s3_bucket" "state" {
  bucket = "${var.name}-tfstate-${local.account_id}"
}

resource "aws_s3_bucket_versioning" "state" {
  bucket = aws_s3_bucket.state.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "state" {
  bucket = aws_s3_bucket.state.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}

resource "aws_s3_bucket_public_access_block" "state" {
  bucket                  = aws_s3_bucket.state.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_lifecycle_configuration" "state" {
  bucket = aws_s3_bucket.state.id
  rule {
    id     = "expire-old-state-versions"
    status = "Enabled"
    filter {}
    noncurrent_version_expiration { noncurrent_days = 90 }
    abort_incomplete_multipart_upload { days_after_initiation = 7 }
  }
}

# --- Container registry ------------------------------------------------------------------
resource "aws_ecr_repository" "app" {
  name                 = var.name
  image_tag_mutability = "IMMUTABLE" # tags are git SHAs
  image_scanning_configuration { scan_on_push = true }
}

resource "aws_ecr_lifecycle_policy" "app" {
  repository = aws_ecr_repository.app.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep the last 15 images"
      selection    = { tagStatus = "any", countType = "imageCountMoreThan", countNumber = 15 }
      action       = { type = "expire" }
    }]
  })
}

# --- GitHub Actions -> AWS (OIDC, no stored keys) ------------------------------------------
resource "aws_iam_openid_connect_provider" "github" {
  count          = var.create_github_oidc_provider ? 1 : 0
  url            = "https://${local.github_host}"
  client_id_list = ["sts.amazonaws.com"]
}

data "aws_iam_openid_connect_provider" "github" {
  count = var.create_github_oidc_provider ? 0 : 1
  url   = "https://${local.github_host}"
}

locals {
  github_oidc_arn = var.create_github_oidc_provider ? aws_iam_openid_connect_provider.github[0].arn : data.aws_iam_openid_connect_provider.github[0].arn
}

data "aws_iam_policy_document" "deploy_trust" {
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [local.github_oidc_arn]
    }
    condition {
      test     = "StringEquals"
      variable = "${local.github_host}:aud"
      values   = ["sts.amazonaws.com"]
    }
    # Only workflow runs for pushes to (or manual runs on) the deploy branch can deploy.
    # The trust is the branch, not a GitHub environment (ADR 0008). The subject carries the
    # immutable owner and repo IDs (ADR 0010).
    condition {
      test     = "StringEquals"
      variable = "${local.github_host}:sub"
      values   = ["${var.github_subject_prefix}:ref:refs/heads/${var.deploy_branch}"]
    }
    # And only deploy.yml: no other workflow file that lands on main can deploy (ADR 0018).
    condition {
      test     = "StringEquals"
      variable = "${local.github_host}:job_workflow_ref"
      values   = ["${local.github_repo}/.github/workflows/deploy.yml@refs/heads/${var.deploy_branch}"]
    }
  }
}

# --- Ceiling for the app's Lambda roles (ADR 0010) --------------------------------------
# The pipeline creates klift-api and klift-migrate, but only with this boundary attached. A role
# can never do more than its boundary allows, whatever policies the pipeline gives it.
# If a function needs a new AWS permission, add it here and re-apply bootstrap first.
data "aws_iam_policy_document" "app_boundary" {
  statement {
    sid       = "Logs"
    actions   = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["*"]
  }
  statement {
    sid = "VpcNetworking" # what AWSLambdaVPCAccessExecutionRole grants
    actions = [
      "ec2:CreateNetworkInterface", "ec2:DescribeNetworkInterfaces", "ec2:DescribeSubnets",
      "ec2:DeleteNetworkInterface", "ec2:AssignPrivateIpAddresses", "ec2:UnassignPrivateIpAddresses",
    ]
    resources = ["*"]
  }
  statement {
    sid       = "AppDatabaseLogin"
    actions   = ["rds-db:connect"]
    resources = ["arn:aws:rds-db:${var.region}:${local.account_id}:dbuser:*/klift_app"]
  }
}

resource "aws_iam_policy" "app_boundary" {
  name        = "${var.name}-app-boundary"
  description = "Upper limit for the Lambda roles that the deploy pipeline creates."
  policy      = data.aws_iam_policy_document.app_boundary.json
}

locals {
  # The only roles the pipeline manages. Never its own role or the plan role.
  app_role_arns = [for fn in ["api", "migrate"] : "arn:aws:iam::${local.account_id}:role/${var.name}-${fn}"]
}

resource "aws_iam_role" "deploy" {
  name                 = "${var.name}-github-deploy"
  assume_role_policy   = data.aws_iam_policy_document.deploy_trust.json
  max_session_duration = 3600
}

# What the pipeline needs to run `terraform apply` on infra/app and roll out code.
# Regional services are limited to var.region, Lambda to functions named klift-*, and IAM to
# the two app roles, which must carry the boundary above (ADR 0010).
data "aws_iam_policy_document" "deploy" {
  statement {
    sid = "RegionalServices"
    actions = [
      "ec2:*", "rds:*", "apigateway:*", "cognito-idp:*", "acm:*", "logs:*",
      "kms:DescribeKey", "kms:CreateGrant", "kms:ListAliases",
    ]
    resources = ["*"]
    condition {
      test     = "StringEquals"
      variable = "aws:RequestedRegion"
      values   = [var.region]
    }
  }
  statement {
    # Not every function in the account: changing another function's code would borrow its role.
    sid       = "AppFunctions"
    actions   = ["lambda:*"]
    resources = ["arn:aws:lambda:${var.region}:${local.account_id}:function:${var.name}-*"]
  }
  statement {
    sid       = "EcrPush"
    actions   = ["ecr:*"]
    resources = [aws_ecr_repository.app.arn]
  }
  statement {
    sid       = "EcrLogin"
    actions   = ["ecr:GetAuthorizationToken"]
    resources = ["*"]
  }
  statement {
    sid       = "StateBucket"
    actions   = ["s3:ListBucket", "s3:GetBucketVersioning"]
    resources = [aws_s3_bucket.state.arn]
  }
  statement {
    sid       = "StateObjects"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"] # DeleteObject: S3 native lock file
    resources = ["${aws_s3_bucket.state.arn}/*"]
  }
  statement {
    # No iam:PutRolePermissionsBoundary or iam:DeleteRolePermissionsBoundary: the pipeline
    # cannot lift the ceiling. No iam:UpdateAssumeRolePolicy: it cannot let anyone else assume the
    # app roles (ADR 0018).
    sid = "AppRoles"
    actions = [
      "iam:DeleteRole", "iam:GetRole", "iam:UpdateRole", "iam:TagRole", "iam:UntagRole",
      "iam:ListInstanceProfilesForRole", "iam:ListAttachedRolePolicies",
      "iam:GetRolePolicy", "iam:ListRolePolicies",
    ]
    resources = local.app_role_arns
  }
  statement {
    sid = "AppRolesOnlyWithBoundary"
    actions = [
      "iam:CreateRole", "iam:AttachRolePolicy", "iam:DetachRolePolicy",
      "iam:PutRolePolicy", "iam:DeleteRolePolicy",
    ]
    resources = local.app_role_arns
    condition {
      test     = "StringEquals"
      variable = "iam:PermissionsBoundary"
      values   = [aws_iam_policy.app_boundary.arn]
    }
  }
  statement {
    sid       = "PassAppRolesToLambda"
    actions   = ["iam:PassRole"]
    resources = local.app_role_arns
    condition {
      test     = "StringEquals"
      variable = "iam:PassedToService"
      values   = ["lambda.amazonaws.com"]
    }
  }
  statement {
    sid       = "ReadManagedPolicies"
    actions   = ["iam:GetPolicy", "iam:GetPolicyVersion"]
    resources = ["arn:aws:iam::aws:policy/*"]
  }
  statement {
    sid       = "ServiceLinkedRoles" # first use of RDS / API Gateway custom domains in the account
    actions   = ["iam:CreateServiceLinkedRole"]
    resources = ["*"]
    condition {
      test     = "StringEquals"
      variable = "iam:AWSServiceName"
      values   = ["rds.amazonaws.com", "ops.apigateway.amazonaws.com"]
    }
  }
  statement {
    sid       = "Dns"
    actions   = ["route53:GetHostedZone", "route53:ListHostedZones", "route53:ListResourceRecordSets", "route53:ChangeResourceRecordSets", "route53:GetChange", "route53:ListTagsForResource"]
    resources = ["*"]
  }
  statement {
    # RDS creates the master-password secret on the caller's behalf (manage_master_user_password),
    # and the pipeline reads it to hand it to klift-migrate (ADR 0007). RDS-managed secrets only.
    sid = "RdsManagedSecret"
    actions = [
      "secretsmanager:CreateSecret", "secretsmanager:TagResource", "secretsmanager:DescribeSecret",
      "secretsmanager:GetSecretValue", "secretsmanager:DeleteSecret",
    ]
    resources = ["arn:aws:secretsmanager:${var.region}:${local.account_id}:secret:rds!cluster-*"]
  }
  statement {
    # Only the pipeline may call /readyz, which wakes the database (ADR 0008).
    sid       = "SmokeTestReadyz"
    actions   = ["execute-api:Invoke"]
    resources = ["arn:aws:execute-api:${var.region}:${local.account_id}:*/*/GET/readyz"]
  }
  statement {
    sid = "AlertsTopic"
    actions = [
      "sns:CreateTopic", "sns:DeleteTopic", "sns:GetTopicAttributes", "sns:SetTopicAttributes",
      "sns:Subscribe", "sns:Unsubscribe", "sns:GetSubscriptionAttributes", "sns:SetSubscriptionAttributes",
      "sns:ListSubscriptionsByTopic", "sns:ListTagsForResource", "sns:TagResource", "sns:UntagResource",
    ]
    resources = ["arn:aws:sns:${var.region}:${local.account_id}:${var.name}-*"]
  }
  statement {
    sid       = "Alarms"
    actions   = ["cloudwatch:PutMetricAlarm", "cloudwatch:DeleteAlarms", "cloudwatch:ListTagsForResource", "cloudwatch:TagResource", "cloudwatch:UntagResource"]
    resources = ["arn:aws:cloudwatch:${var.region}:${local.account_id}:alarm:${var.name}-*"]
  }
  statement {
    sid       = "DescribeAlarms" # no resource-level scoping for reads
    actions   = ["cloudwatch:DescribeAlarms"]
    resources = ["*"]
  }
  statement {
    sid       = "Budget"
    actions   = ["budgets:*"]
    resources = ["arn:aws:budgets::${local.account_id}:budget/${var.name}-*"]
  }
  # What a deploy never does (ADR 0018). The allows above are broad (rds:*, cognito-idp:*, ec2:*),
  # so a stolen deploy token could otherwise delete the database and its backups, sign in as the
  # user, or open the private network to the internet. These need the bootstrap admin instead.
  statement {
    sid    = "NeverInADeploy"
    effect = "Deny"
    actions = [
      "rds:DeleteDBCluster", "rds:DeleteDBInstance", "rds:DeleteDBClusterSnapshot", "rds:DeleteDBSnapshot",
      "rds:DeleteDBClusterAutomatedBackup", "rds:DeleteDBInstanceAutomatedBackup",
      "rds:ModifyDBClusterSnapshotAttribute", "rds:ModifyDBSnapshotAttribute", # sharing snapshots
      "cognito-idp:DeleteUserPool", "cognito-idp:AdminDeleteUser", "cognito-idp:AdminSetUserPassword",
      "cognito-idp:AdminResetUserPassword", "cognito-idp:AdminInitiateAuth",
      "cognito-idp:AdminRespondToAuthChallenge", "cognito-idp:AdminUpdateUserAttributes",
      "cognito-idp:AdminSetUserMFAPreference",
      "lambda:CreateFunctionUrlConfig", "lambda:UpdateFunctionUrlConfig",
      "ec2:CreateInternetGateway", "ec2:AttachInternetGateway", "ec2:CreateEgressOnlyInternetGateway",
      "ec2:CreateNatGateway",
    ]
    resources = ["*"]
  }
  statement {
    # Only API Gateway may be allowed to invoke the functions.
    sid       = "InvokeOnlyFromApiGateway"
    effect    = "Deny"
    actions   = ["lambda:AddPermission"]
    resources = ["*"]
    condition {
      test     = "StringNotEquals"
      variable = "lambda:Principal"
      values   = ["apigateway.amazonaws.com"]
    }
  }
}

resource "aws_iam_role_policy" "deploy" {
  name   = "deploy"
  role   = aws_iam_role.deploy.id
  policy = data.aws_iam_policy_document.deploy.json
}

# --- Read-only role for `terraform plan` on pull requests (ADR 0009) ---------------------
# Trusts pull_request runs of plan.yml in this repo. Fork PRs get no OIDC token, and plan.yml
# runs only for branches of this repo. The role can read, never write: no apply, no lock file.
data "aws_iam_policy_document" "plan_trust" {
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [local.github_oidc_arn]
    }
    condition {
      test     = "StringEquals"
      variable = "${local.github_host}:aud"
      values   = ["sts.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "${local.github_host}:sub"
      values   = ["${var.github_subject_prefix}:pull_request"]
    }
    # Only the plan workflow (ADR 0018). Weaker than on deploy (a pull request can edit plan.yml),
    # but other pull_request workflows cannot use the role.
    condition {
      test     = "StringLike"
      variable = "${local.github_host}:job_workflow_ref"
      values   = ["${local.github_repo}/.github/workflows/plan.yml@refs/pull/*/merge"]
    }
  }
}

resource "aws_iam_role" "plan" {
  name                 = "${var.name}-github-plan"
  assume_role_policy   = data.aws_iam_policy_document.plan_trust.json
  max_session_duration = 3600
}

resource "aws_iam_role_policy_attachment" "plan_read_only" {
  role       = aws_iam_role.plan.name
  policy_arn = "arn:aws:iam::aws:policy/ReadOnlyAccess"
}

# ReadOnlyAccess can read data, not only configuration. Plan needs the state file and nothing
# else: deny secret values, decryption, parameters and every other S3 object.
data "aws_iam_policy_document" "plan_guard" {
  statement {
    sid    = "NoSecretValues"
    effect = "Deny"
    actions = [
      "secretsmanager:GetSecretValue", "kms:Decrypt", "ssm:GetParameter", "ssm:GetParameters",
      "ssm:GetParametersByPath", "lambda:InvokeFunction", "execute-api:Invoke",
    ]
    resources = ["*"]
  }
  statement {
    sid           = "OnlyStateObjects"
    effect        = "Deny"
    actions       = ["s3:GetObject", "s3:GetObjectVersion"]
    not_resources = ["${aws_s3_bucket.state.arn}/app/*"]
  }
}

resource "aws_iam_role_policy" "plan_guard" {
  name   = "read-only-guard"
  role   = aws_iam_role.plan.id
  policy = data.aws_iam_policy_document.plan_guard.json
}
