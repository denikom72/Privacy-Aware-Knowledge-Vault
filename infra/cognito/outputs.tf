output "user_pool_id" {
  description = "The ID of the Cognito User Pool."
  value       = aws_cognito_user_pool.main.id
}

output "user_pool_arn" {
  description = "The ARN of the Cognito User Pool."
  value       = aws_cognito_user_pool.main.arn
}

output "user_pool_client_id" {
  description = "The ID of the Cognito User Pool App Client."
  value       = aws_cognito_user_pool_client.main.id
}

output "cognito_domain" {
  description = "The domain URL for the Cognito User Pool hosted UI."
  value       = aws_cognito_user_pool_domain.main.domain
}
