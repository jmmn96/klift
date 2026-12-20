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
  description = "Your email: the first (and only) app user, and where budget alerts go."
  type        = string
  sensitive   = true # Actions logs are public: plan/apply print (sensitive)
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
  description = "Extra sign-in redirect URLs, e.g. for running the web app locally against Cognito."
  type        = list(string)
  default     = ["http://localhost:8000/"]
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
  description = "Days of automated backups (point-in-time restore window). The AWS Free plan refuses more than 1 (ADR 0012); raise it after upgrading to the paid plan."
  type        = number
  default     = 1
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
