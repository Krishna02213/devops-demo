# Expose the created bucket name for Helm/application configuration.
output "bucket_name" {
  # Return the actual bucket name recorded by the provider.
  value = aws_s3_bucket.pdfs.id
}

# Expose a dev/prod map of IAM role ARNs used on Helm service accounts.
output "role_arns" {
  # Build a map from each environment name to its matching role ARN.
  value = { for environment, role in aws_iam_role.app_s3 : environment => role.arn }
}

# Expose the Kubernetes identity name that IAM trust expects.
output "service_account_name" {
  # Return the exact identity name used in the IAM trust subject.
  value = var.service_account_name
}

# Expose the separate dev/pdfs and prod/pdfs object prefixes.
output "prefixes" {
  # Build a dev/prod map of the permitted PDF object prefixes.
  value = { for environment in local.environments : environment => "${environment}/pdfs" }
}
