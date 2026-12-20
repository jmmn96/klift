variable "region" {
  type    = string
  default = "eu-north-1"
}

variable "name" {
  type    = string
  default = "klift"
}

variable "github_subject_prefix" {
  description = <<-EOT
    Start of the OIDC subject GitHub puts in this repo's tokens. Read it, do not build it:
    gh api repos/<owner>/<repo>/actions/oidc/customization/sub --jq .sub_claim_prefix
    Deleting and recreating the repo changes it.
  EOT
  type        = string
  validation {
    condition     = can(regex("^repo:[^/@:*?]+@[0-9]+/[^/@:*?]+@[0-9]+$", var.github_subject_prefix))
    error_message = "Use the form repo:<owner>@<owner id>/<repo>@<repo id>, with no wildcards."
  }
}

variable "create_github_oidc_provider" {
  description = "Set false if the account already has the token.actions.githubusercontent.com provider."
  type        = bool
  default     = true
}

variable "deploy_branch" {
  description = "The only branch whose workflow runs may assume the deploy role."
  type        = string
  default     = "main"
}
