output "bucket_name" {
  value = aws_s3_bucket.pdfs.id
}

output "role_arns" {
  value = { for environment, role in aws_iam_role.app_s3 : environment => role.arn }
}

output "service_account_name" {
  value = var.service_account_name
}

output "prefixes" {
  value = { for environment in local.environments : environment => "${environment}/pdfs" }
}
