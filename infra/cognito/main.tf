resource "aws_cognito_user_pool" "main" {
  name = "${var.project_name}-user-pool"

  auto_verified_attributes = ["email"]

  username_attributes = ["email"]

  schema {
    name     = "email"
    attribute_data_type = "String"
    mutable  = true
    required = true
  }

  password_policy {
    minimum_length    = 8
    require_lowercase = true
    require_numbers   = true
    require_symbols   = true
    require_uppercase = true
  }

  tags = {
    Name = "${var.project_name}-user-pool"
  }
}

resource "aws_cognito_user_pool_client" "main" {
  name                                 = "${var.project_name}-app-client"
  user_pool_id                         = aws_cognito_user_pool.main.id
  generate_secret                      = true
  explicit_auth_flows                  = ["ADMIN_NO_SRP_AUTH", "USER_PASSWORD_AUTH"]
  allowed_oauth_flows                  = ["code", "implicit"]
  allowed_oauth_scopes                 = ["openid", "email", "profile"]
  allowed_oauth_flows_user_pool_client = true
  callback_urls                        = ["http://localhost:3000", "https://your-frontend-domain.com/login/oauth2/code/cognito"]
  logout_urls                          = ["http://localhost:3000", "https://your-frontend-domain.com"]

  tags = {
    Name = "${var.project_name}-app-client"
  }
}

resource "aws_cognito_user_pool_domain" "main" {
  domain       = var.cognito_domain_prefix
  user_pool_id = aws_cognito_user_pool.main.id
}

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
