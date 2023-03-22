terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  required_version = ">= 1.4.0"

  # backend "s3" {
  #   bucket         = "privacyvault-terraform-state"
  #   key            = "privacyvault/terraform.tfstate"
  #   region         = "eu-central-1"
  #   encrypt        = true
  #   dynamodb_table = "privacyvault-terraform-locks"
  # }
}

provider "aws" {
  region = var.aws_region
}

data "aws_caller_identity" "current" {}

# --- Networking ---
module "networking" {
  source = "./networking"

  project_name = var.project_name
  aws_region   = var.aws_region
}

# --- ECR ---
module "ecr" {
  source = "./ecr"

  project_name = var.project_name
}

# --- S3 ---
module "s3" {
  source = "./s3"

  project_name   = var.project_name
  aws_account_id = data.aws_caller_identity.current.account_id
}

# --- RDS ---
module "rds" {
  source = "./rds"

  project_name    = var.project_name
  vpc_id          = module.networking.vpc_id
  private_subnets = module.networking.private_subnets
  db_username     = var.db_username
  db_password     = var.db_password
}

# --- IAM ---
module "iam" {
  source = "./iam"

  project_name = var.project_name
}

# --- Cognito ---
module "cognito" {
  source = "./cognito"

  project_name          = var.project_name
  cognito_domain_prefix = var.cognito_domain_prefix
}

# --- ECS ---
module "ecs" {
  source = "./ecs"

  project_name    = var.project_name
  aws_region      = var.aws_region
  vpc_id          = module.networking.vpc_id
  public_subnets  = module.networking.public_subnets
  private_subnets = module.networking.private_subnets

  ecs_task_execution_role_arn = module.iam.ecs_task_execution_role_arn

  documents_service_ecr_repo_url = module.ecr.documents_service_ecr_repo_url
  search_service_ecr_repo_url    = module.ecr.search_service_ecr_repo_url
  audit_service_ecr_repo_url     = module.ecr.audit_service_ecr_repo_url

  db_username         = var.db_username
  db_password         = var.db_password
  rds_endpoint        = module.rds.db_instance_endpoint
  s3_documents_bucket = module.s3.documents_bucket_name
  s3_kms_key_arn      = module.s3.kms_key_arn
}

# --- API Gateway ---
module "apigw" {
  source = "./apigw"

  project_name     = var.project_name
  aws_region       = var.aws_region
  vpc_link_id      = module.ecs.vpc_link_id
  alb_listener_arn = module.ecs.alb_listener_arn

  cognito_user_pool_id        = module.cognito.user_pool_id
  cognito_user_pool_client_id = module.cognito.user_pool_client_id
}
