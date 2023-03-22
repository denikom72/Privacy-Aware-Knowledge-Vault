output "ecs_cluster_name" {
  description = "Name of the ECS cluster."
  value       = aws_ecs_cluster.main.name
}

output "alb_listener_arn" {
  description = "ARN of the ALB HTTP listener."
  value       = aws_lb_listener.http.arn
}

output "vpc_link_id" {
  description = "The ID of the VPC Link for API Gateway v2."
  value       = aws_apigatewayv2_vpc_link.main.id
}