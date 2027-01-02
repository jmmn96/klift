variable "region" {
  type    = string
  default = "eu-north-1"
}

variable "name" {
  type    = string
  default = "klift"
}

variable "image_tag" {
  description = "Image tag in the ECR repo (the git SHA). Used when the functions are first created; the pipeline rolls out later versions."
  type        = string
}

variable "admin_email" {
  description = "Your email: where budget and database alerts go."
  type        = string
  sensitive   = true # Actions logs are public: plan/apply print (sensitive)
}

variable "apple_sign_in" {
  description = "Offer Sign in with Apple. Anyone with an Apple Account can then sign up. Run infra/apple-sign-in.sh first (ADR 0063)."
  type        = bool
  default     = false
}

variable "domain_name" {
  description = "Optional custom domain, e.g. lift.example.com. Empty = use the API Gateway URL."
  type        = string
  default     = ""
}

variable "route53_zone_id" {
  description = "Hosted zone for domain_name. Required when domain_name is set."
  type        = string
  default     = ""
}

variable "extra_callback_urls" {
  description = "Extra sign-in redirect URLs. Empty for the live app: a local copy runs with AUTH_MODE=dev and needs none (ADR 0079)."
  type        = list(string)
  default     = []
}

variable "db_max_acu" {
  description = "Upper limit for Aurora Serverless v2 capacity. 1 ACU is about 2 GiB of memory."
  type        = number
  default     = 2
}

variable "db_auto_pause_seconds" {
  description = "Idle time before the database pauses (300 s to 1 day). Shorter = cheaper, more cold starts."
  type        = number
  default     = 300
}

variable "db_backup_retention_days" {
  description = "Days of automated backups (point-in-time restore window). 7 on the paid plan (ADR 0013); the Free plan allowed only 1."
  type        = number
  default     = 7
  validation {
    condition     = var.db_backup_retention_days >= 1 && var.db_backup_retention_days <= 35
    error_message = "Aurora keeps 1 to 35 days of backups."
  }
}

variable "monthly_budget_usd" {
  description = "Account-wide monthly cost alert."
  type        = number
  default     = 10
}
