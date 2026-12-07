# Allow the AWS deployment region to be supplied as an input variable.
variable "region" {
  # Require this input to be text.
  type = string
  # Default to the Mumbai region used by this project.
  default = "ap-south-1"
}

# Allow the existing EKS cluster name to be supplied as an input variable.
variable "cluster_name" {
  # Require this input to be text.
  type = string
  # Default to the existing EKS cluster name.
  default = "devops-demo"
}

# Keep the IAM trust subject aligned with the Helm-managed service account name.
variable "service_account_name" {
  # Require this input to be text.
  type = string
  # Default to the Helm service account that assumes the application S3 role.
  default = "devops-demo-s3"
}
