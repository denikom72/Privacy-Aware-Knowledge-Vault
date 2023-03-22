output "vpc_id" {
  description = "The ID of the created VPC."
  value       = module.networking.vpc_id
}

output "public_subnets" {
  description = "List of public subnet IDs."
  value       = module.networking.public_subnets
}

output "private_subnets" {
  description = "List of private subnet IDs."
  value       = module.networking.private_subnets
}

output "documents_service_ecr_repo_url" {
  description = "URL of the ECR repository for the documents service."
  value       = module.ecr.documents_service_ecr_repo_url
}

output "ecs_cluster_name" {
  description = "Name of the ECS cluster."
  value       = module.ecs.ecs_cluster_name
}

output "rds_endpoint" {
  description = "The endpoint of the RDS PostgreSQL instance."
  value       = module.rds.db_instance_endpoint
}

output "cognito_user_pool_id" {
  description = "The ID of the Cognito User Pool."
  value       = module.cognito.user_pool_id
}

output "cognito_user_pool_client_id" {
  description = "The ID of the Cognito User Pool App Client."
  value       = module.cognito.user_pool_client_id
}

output "api_gateway_url" {
  description = "The base URL of the API Gateway."
  value       = module.apigw.api_gateway_url
}
