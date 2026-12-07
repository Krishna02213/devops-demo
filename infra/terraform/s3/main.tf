# Read the currently authenticated AWS account ID; this does not create an IAM identity.
data "aws_caller_identity" "current" {}
# Read the existing EKS cluster, including its OIDC issuer; this module does not create EKS.
data "aws_eks_cluster" "app" {
  # Look up this existing cluster by its configured name.
  name = var.cluster_name
}

# Compute shared names, the environment set and approved runtime actions once.
locals {
  # Build a set of the two namespaces; for_each will create one role/policy for each.
  environments = toset(["dev", "prod"])
  # Combine project, account and region to reduce globally unique S3 bucket-name collisions.
  bucket_name = "devops-demo-pdfs-${data.aws_caller_identity.current.account_id}-${var.region}"
  # Remove https:// because IAM OIDC provider ARNs and condition keys use the issuer hostname/path.
  issuer = trimprefix(data.aws_eks_cluster.app.identity[0].oidc[0].issuer, "https://")
  # Generated deterministically from s3_storage.py, then scoped below per environment.
  # Load only the approved GetObject/PutObject list, not the broader generated Autopilot baseline.
  runtime_actions = jsondecode(file("${path.module}/generated/runtime-actions.json"))
}

# Create/manage the private PDF bucket while keeping accidental deletion protection below.
resource "aws_s3_bucket" "pdfs" {
  # Set the bucket's account-and-region-specific name.
  bucket = local.bucket_name
  # Refuse Terraform destruction of a nonempty bucket instead of deleting the stored PDFs.
  force_destroy = false
}

# Block public ACLs and public bucket policies for the application PDF bucket.
resource "aws_s3_bucket_public_access_block" "pdfs" {
  # Associate all public-access restrictions with the managed PDF bucket.
  bucket = aws_s3_bucket.pdfs.id
  # Reject attempts to apply public ACLs.
  block_public_acls = true
  # Reject new bucket policies that grant public access.
  block_public_policy = true
  # Ignore public ACL grants even if they exist.
  ignore_public_acls = true
  # Restrict access if a public bucket policy is detected.
  restrict_public_buckets = true
}

# Make the bucket owner own uploaded objects and disable object ACLs.
resource "aws_s3_bucket_ownership_controls" "pdfs" {
  # Associate this control/policy with the same managed PDF bucket.
  bucket = aws_s3_bucket.pdfs.id
  # Configure the ownership or default-encryption rule for this bucket.
  rule {
    # Use bucket-owner enforcement; applications do not need PutObjectAcl permission.
    object_ownership = "BucketOwnerEnforced"
  }
}

# Enable automatic S3-managed AES256 encryption at rest for uploaded objects.
resource "aws_s3_bucket_server_side_encryption_configuration" "pdfs" {
  # Associate this control/policy with the same managed PDF bucket.
  bucket = aws_s3_bucket.pdfs.id
  # Configure the ownership or default-encryption rule for this bucket.
  rule {
    # Apply server-side encryption automatically when storing new S3 objects.
    apply_server_side_encryption_by_default {
      # Use SSE-S3 AES256 encryption, avoiding a separate customer-managed KMS key in this lab.
      sse_algorithm = "AES256"
    }
  }
}

# Attach a bucket-wide policy that denies insecure HTTP access.
resource "aws_s3_bucket_policy" "https_only" {
  # Associate this control/policy with the same managed PDF bucket.
  bucket = aws_s3_bucket.pdfs.id
  # Build valid IAM/bucket policy JSON from the Terraform expression below.
  policy = jsonencode({
    # Select the IAM policy language version, not this application's version.
    Version = "2012-10-17"
    # Group the permission or deny rules that make up this policy.
    Statement = [{
      # Give the explicit HTTPS-only deny rule a readable identifier.
      Sid = "DenyInsecureTransport"
      # Make the insecure-transport restriction override any Allow that might otherwise apply.
      Effect = "Deny"
      # Apply this insecure-transport deny to every caller, including authenticated callers.
      Principal = "*"
      # Deny every S3 operation when the insecure-transport condition below matches.
      Action = "s3:*"
      # Cover both the bucket ARN and all objects within the bucket.
      Resource = [aws_s3_bucket.pdfs.arn, "${aws_s3_bucket.pdfs.arn}/*"]
      # Match requests that are not using HTTPS (aws:SecureTransport is false).
      Condition = { Bool = { "aws:SecureTransport" = "false" } }
    }]
  })
}

# Create one application IAM role per environment; its trust is restricted to the matching service account.
resource "aws_iam_role" "app_s3" {
  # Create a separate instance of this resource for each of dev and prod.
  for_each = local.environments
  # Give each environment's role a separate name to keep identities distinct.
  name = "devops-demo-${each.key}-s3-role"
  # Define who may assume this role; S3 actions are granted by the separate inline policy.
  assume_role_policy = jsonencode({
    # Select the IAM policy language version, not this application's version.
    Version = "2012-10-17"
    # Group the permission or deny rules that make up this policy.
    Statement = [{
      # Allow the following web-identity assumption only when the principal and conditions match.
      Effect = "Allow"
      # Select the trusted external OIDC identity provider.
      Principal = {
        # Trust only this cluster's IAM OIDC provider in the current AWS account.
        Federated = "arn:aws:iam::${data.aws_caller_identity.current.account_id}:oidc-provider/${local.issuer}"
      }
      # Allow STS to exchange the projected service-account token for temporary role credentials.
      Action = "sts:AssumeRoleWithWebIdentity"
      # Require both the intended token audience and the exact Kubernetes service-account subject.
      Condition = {
        # Use exact matching for token claims; there are no namespace or service-account wildcards.
        StringEquals = {
          # Accept tokens intended for AWS STS only.
          "${local.issuer}:aud" = "sts.amazonaws.com"
          # Allow only system:serviceaccount:<dev-or-prod>:<configured-name> to assume its matching role.
          "${local.issuer}:sub" = "system:serviceaccount:${each.key}:${var.service_account_name}"
        }
      }
    }]
  })
}

# Attach the minimal PDF read/write permissions to each environment's IAM role.
resource "aws_iam_role_policy" "app_s3" {
  # Create a separate instance of this resource for each of dev and prod.
  for_each = local.environments
  # Name the inline least-privilege application permission policy.
  name = "pdf-object-access"
  # Attach each policy to the IAM role created for the same environment.
  role = aws_iam_role.app_s3[each.key].id
  # Build valid IAM/bucket policy JSON from the Terraform expression below.
  policy = jsonencode({
    # Select the IAM policy language version, not this application's version.
    Version = "2012-10-17"
    # Group the permission or deny rules that make up this policy.
    Statement = [{
      # Permit the runtime operations listed below only on this environment's objects.
      Effect = "Allow"
      # Use the approved two-action list: s3:GetObject and s3:PutObject.
      Action = local.runtime_actions
      # Restrict access to this bucket's environment/pdf prefix; no other environment, listing or deletion is granted.
      Resource = "${aws_s3_bucket.pdfs.arn}/${each.key}/pdfs/*"
    }]
  })
}
