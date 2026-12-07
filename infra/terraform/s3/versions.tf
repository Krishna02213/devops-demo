terraform {
  required_version = ">= 1.6, < 2.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "= 6.75.0"
    }
  }
}

provider "aws" {
  region              = var.region
  allowed_account_ids = ["946935221576"]
  default_tags {
    tags = {
      Project   = "devops-demo"
      ManagedBy = "Terraform"
    }
  }
}
