# Cognito user pool on the Lite plan (free up to 10,000 monthly active users).
# Self sign-up with email is off: an administrator adds people (README, step 5). With Sign in with Apple on, anyone can sign up with that (ADR 0062).
resource "aws_cognito_user_pool" "this" {
  name                     = local.name
  user_pool_tier           = "LITE"
  username_attributes      = ["email"]
  auto_verified_attributes = ["email"]
  deletion_protection      = "ACTIVE"
  mfa_configuration        = "OPTIONAL"

  software_token_mfa_configuration { enabled = true }

  admin_create_user_config { allow_admin_create_user_only = true }

  password_policy {
    minimum_length                   = 12
    require_lowercase                = true
    require_uppercase                = true
    require_numbers                  = true
    require_symbols                  = false
    temporary_password_validity_days = 7
  }

  account_recovery_setting {
    recovery_mechanism {
      name     = "verified_email"
      priority = 1
    }
  }
}

resource "random_id" "domain" {
  byte_length = 3
}

resource "aws_cognito_user_pool_domain" "this" {
  domain       = "${local.name}-${random_id.domain.hex}" # <domain>.auth.<region>.amazoncognito.com
  user_pool_id = aws_cognito_user_pool.this.id
}

resource "aws_cognito_user_pool_client" "web" {
  name                                 = "${local.name}-web"
  user_pool_id                         = aws_cognito_user_pool.this.id
  generate_secret                      = false # public client: browser and iOS use PKCE
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes                 = ["openid", "email"]
  supported_identity_providers         = local.sign_in_with
  callback_urls                        = concat(["${local.app_url}/", local.ios_auth_url], var.extra_callback_urls)
  logout_urls                          = concat(["${local.app_url}/", local.ios_auth_url], var.extra_callback_urls)
  explicit_auth_flows                  = ["ALLOW_REFRESH_TOKEN_AUTH", "ALLOW_USER_SRP_AUTH"]
  prevent_user_existence_errors        = "ENABLED"
  enable_token_revocation              = true
  access_token_validity                = 60
  id_token_validity                    = 60
  refresh_token_validity               = 30

  token_validity_units {
    access_token  = "minutes"
    id_token      = "minutes"
    refresh_token = "days"
  }
}

# Only for deleting your own sign-in (ADR 0061). Someone signs in again through this client, and with the token of that sign-in they
# call Cognito's DeleteUser themselves: no AWS permission is involved. The API refuses its tokens, because it accepts only the client above, and
# the tokens of everyday use don't get this scope.
resource "aws_cognito_user_pool_client" "delete" {
  name                                 = "${local.name}-delete"
  user_pool_id                         = aws_cognito_user_pool.this.id
  generate_secret                      = false
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes                 = ["aws.cognito.signin.user.admin"]
  supported_identity_providers         = local.sign_in_with
  callback_urls                        = aws_cognito_user_pool_client.web.callback_urls
  logout_urls                          = aws_cognito_user_pool_client.web.logout_urls
  explicit_auth_flows                  = ["ALLOW_REFRESH_TOKEN_AUTH"] # empty would mean Cognito's defaults, which are more
  write_attributes                     = ["locale"]                   # the scope can change what a client may write: not the email address
  prevent_user_existence_errors        = "ENABLED"
  enable_token_revocation              = true
  access_token_validity                = 5 # the least Cognito allows
  id_token_validity                    = 5
  refresh_token_validity               = 60

  token_validity_units {
    access_token  = "minutes"
    id_token      = "minutes"
    refresh_token = "minutes"
  }
}

# Terraform made the owner's sign-in until ADR 0061. It lets go of it and deletes nothing. Otherwise the next deploy would bring back a
# sign-in that its owner deleted.
removed {
  from = aws_cognito_user.admin
  lifecycle { destroy = false }
}

# The user pool's public signing keys, handed to the API function so it can check tokens
# without any internet access. Cognito does not rotate user pool keys; if that ever
# changes, the next apply refreshes them.
data "http" "jwks" {
  url = "https://cognito-idp.${var.region}.amazonaws.com/${aws_cognito_user_pool.this.id}/.well-known/jwks.json"
  lifecycle {
    postcondition {
      condition     = self.status_code == 200
      error_message = "Could not read the Cognito signing keys."
    }
  }
}

locals {
  # infra/apple-sign-in.sh makes the provider first: Apple's private key would end up in Terraform's state (ADR 0062)
  sign_in_with = var.apple_sign_in ? ["COGNITO", "SignInWithApple"] : ["COGNITO"]
  ios_auth_url = "klift://auth" # where Cognito returns to in the iPhone app (ADR 0026)
  cognito_base = "https://${aws_cognito_user_pool_domain.this.domain}.auth.${var.region}.amazoncognito.com"
}
