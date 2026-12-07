# Declare Terraform CLI and provider version requirements for this module.
terraform {
  # Allow compatible Terraform 1.x releases from 1.6 onward.
  required_version = ">= 1.6, < 2.0"
  # Declare provider plugins Terraform needs to manage these resources.
  required_providers {
    # Configure the AWS provider dependency.
    aws = {
      # Use the official HashiCorp AWS provider from the Terraform registry.
      source = "hashicorp/aws"
      # Pin the provider version; the generated lockfile records its package checksums.
      version = "= 6.75.0"
    }
  }
}

# Configure where authenticated AWS operations from this module are sent.
provider "aws" {
  # Use the region input consistently for provider operations.
  region = var.region
  # Fail if credentials belong to another account, reducing accidental deployment to the wrong account.
  allowed_account_ids = ["946935221576"]
  # Apply these tags to resources supported by the AWS provider.
  default_tags {
    # Keep project ownership tags together.
    tags = {
      # Label these resources as belonging to the devops-demo project.
      Project = "devops-demo"
      # Record that Terraform manages these resources.
      ManagedBy = "Terraform"
    }
  }
}
