# --- variables.tf for the service submodule ---

variable "project_name" { type = string }
variable "service_name" { type = string }
variable "aws_region" { type = string }
variable "vpc_id" { type = string }
variable "private_subnets" { type = list(string) }
variable "ecs_cluster_id" { type = string }
variable "ecs_task_execution_role_arn" { type = string }
variable "alb_listener_arn" { type = string }
variable "ecs_service_sg_id" { type = string }

variable "container_port" { type = number }
variable "container_cpu" { type = number }
variable "container_memory" { type = number }
variable "container_image_url" { type = string }
variable "container_log_group" { type = string }
variable "alb_path_pattern" { type = string }
variable "environment_vars" { type = map(string) }
