variable "project_name" {
  description = "A unique name for the project, used as a prefix for resources."
  type        = string
}

variable "vpc_id" {
  description = "The ID of the VPC."
  type        = string
}

variable "private_subnets" {
  description = "List of private subnet IDs."
  type        = list(string)
}

variable "db_username" {
  description = "Username for the RDS PostgreSQL database."
  type        = string
}

variable "db_password" {
  description = "Password for the RDS PostgreSQL database. Store securely (e.g., AWS Secrets Manager)."
  type        = string
  sensitive   = true
}
