variable "project_name" {
  description = "A unique name for the project, used as a prefix for resources."
  type        = string
}

variable "s3_documents_bucket_arn" {
  description = "ARN of the S3 bucket for documents."
  type        = string
}

variable "s3_kms_key_arn" {
  description = "ARN of the KMS key used for S3 encryption."
  type        = string
}