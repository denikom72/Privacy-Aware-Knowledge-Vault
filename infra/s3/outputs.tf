output "documents_bucket_name" {
  description = "The name of the S3 bucket for documents."
  value       = aws_s3_bucket.documents.bucket
}

output "documents_bucket_arn" {
  description = "The ARN of the S3 bucket for documents."
  value       = aws_s3_bucket.documents.arn
}

output "kms_key_arn" {
  description = "The ARN of the KMS key used for S3 encryption."
  value       = aws_kms_key.s3_encryption.arn
}
