variable "aws_region" {
  description = "The AWS region to deploy resources in."
  type        = string
  default     = "eu-central-1"
}

variable "project_name" {
  description = "A unique name for the project, used as a prefix for resources."
  type        = string
  default     = "privacyvault"
}

variable "db_username" {
  description = "Username for the RDS PostgreSQL database."
  type        = string
  default     = "pvadmin"
}

variable "db_password" {
  description = "Password for the RDS PostgreSQL database. Store securely (e.g., AWS Secrets Manager)."
  type        = string
  sensitive   = true
}

variable "cognito_domain_prefix" {
  description = "The domain prefix for the Cognito User Pool hosted UI."
  type        = string
}
