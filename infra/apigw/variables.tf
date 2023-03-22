variable "project_name" { type = string }
variable "aws_region" { type = string }
variable "vpc_link_id" { type = string }
variable "alb_listener_arn" { type = string }

# --- Cognito ---
variable "cognito_user_pool_id" { type = string }
variable "cognito_user_pool_client_id" { type = string }