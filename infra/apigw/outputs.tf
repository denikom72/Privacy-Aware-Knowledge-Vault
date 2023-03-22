output "api_gateway_url" {
  description = "The base URL of the API Gateway."
  value       = aws_apigatewayv2_api.main.api_endpoint
}