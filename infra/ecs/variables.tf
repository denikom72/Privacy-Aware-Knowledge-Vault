variable "project_name" { type = string }
variable "aws_region" { type = string }
variable "vpc_id" { type = string }
variable "public_subnets" { type = list(string) }
variable "private_subnets" { type = list(string) }
variable "ecs_task_execution_role_arn" { type = string }

# --- ECR Repo URLs ---
variable "documents_service_ecr_repo_url" { type = string }
variable "search_service_ecr_repo_url" { type = string }
variable "audit_service_ecr_repo_url" { type = string }

# --- Database ---
variable "db_username" { type = string }
variable "db_password" { type = string; sensitive = true }
variable "rds_endpoint" { type = string }

# --- S3 ---
variable "s3_documents_bucket" { type = string }
variable "s3_kms_key_arn" { type = string }

# --- Cognito ---
variable "cognito_user_pool_id" { type = string }
variable "cognito_user_pool_client_id" { type = string }