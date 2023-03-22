variable "project_name" {
  description = "A unique name for the project, used as a prefix for resources."
  type        = string
}

variable "cognito_domain_prefix" {
  description = "The domain prefix for the Cognito User Pool hosted UI."
  type        = string
}
