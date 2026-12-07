data "aws_caller_identity" "current" {}
data "aws_eks_cluster" "app" {
  name = var.cluster_name
}

locals {
  environments = toset(["dev", "prod"])
  bucket_name  = "devops-demo-pdfs-${data.aws_caller_identity.current.account_id}-${var.region}"
  issuer       = trimprefix(data.aws_eks_cluster.app.identity[0].oidc[0].issuer, "https://")
  # Generated deterministically from s3_storage.py, then scoped below per environment.
  runtime_actions = jsondecode(file("${path.module}/generated/runtime-actions.json"))
}

resource "aws_s3_bucket" "pdfs" {
  bucket        = local.bucket_name
  force_destroy = false
}

resource "aws_s3_bucket_public_access_block" "pdfs" {
  bucket                  = aws_s3_bucket.pdfs.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "pdfs" {
  bucket = aws_s3_bucket.pdfs.id
  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "pdfs" {
  bucket = aws_s3_bucket.pdfs.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_policy" "https_only" {
  bucket = aws_s3_bucket.pdfs.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "DenyInsecureTransport"
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource  = [aws_s3_bucket.pdfs.arn, "${aws_s3_bucket.pdfs.arn}/*"]
      Condition = { Bool = { "aws:SecureTransport" = "false" } }
    }]
  })
}

resource "aws_iam_role" "app_s3" {
  for_each = local.environments
  name     = "devops-demo-${each.key}-s3-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Federated = "arn:aws:iam::${data.aws_caller_identity.current.account_id}:oidc-provider/${local.issuer}"
      }
      Action = "sts:AssumeRoleWithWebIdentity"
      Condition = {
        StringEquals = {
          "${local.issuer}:aud" = "sts.amazonaws.com"
          "${local.issuer}:sub" = "system:serviceaccount:${each.key}:${var.service_account_name}"
        }
      }
    }]
  })
}

resource "aws_iam_role_policy" "app_s3" {
  for_each = local.environments
  name     = "pdf-object-access"
  role     = aws_iam_role.app_s3[each.key].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = local.runtime_actions
      Resource = "${aws_s3_bucket.pdfs.arn}/${each.key}/pdfs/*"
    }]
  })
}
