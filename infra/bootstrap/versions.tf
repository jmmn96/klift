terraform {
  required_version = ">= 1.11"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
  }
  # Run once with admin credentials. State is local; after the first apply you can move it
  # into the bucket this stack creates (see README).
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { app = var.name, stack = "bootstrap", managed_by = "terraform" }
  }
}
