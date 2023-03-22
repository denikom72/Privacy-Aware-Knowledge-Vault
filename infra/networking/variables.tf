variable "project_name" {
  description = "A unique name for the project, used as a prefix for resources."
  type        = string
}

variable "aws_region" {
  description = "The AWS region to deploy resources in."
  type        = string
}
