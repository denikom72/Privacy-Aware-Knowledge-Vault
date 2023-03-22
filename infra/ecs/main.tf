# --- ECS Cluster ---
resource "aws_ecs_cluster" "main" {
  name = "${var.project_name}-cluster"
  tags = { Name = "${var.project_name}-ecs-cluster" }
}

# --- CloudWatch Log Groups ---
resource "aws_cloudwatch_log_group" "documents_service" {
  name = "/ecs/${var.project_name}-documents-service"
  retention_in_days = 30
  tags = { Name = "${var.project_name}-documents-log-group" }
}

resource "aws_cloudwatch_log_group" "search_service" {
  name = "/ecs/${var.project_name}-search-service"
  retention_in_days = 30
  tags = { Name = "${var.project_name}-search-log-group" }
}

resource "aws_cloudwatch_log_group" "audit_service" {
  name = "/ecs/${var.project_name}-audit-service"
  retention_in_days = 30
  tags = { Name = "${var.project_name}-audit-log-group" }
}

# --- ALB and Security ---
resource "aws_security_group" "alb_sg" {
  name   = "${var.project_name}-alb-sg"
  vpc_id = var.vpc_id
  ingress {
    protocol    = "tcp"
    from_port   = 80
    to_port     = 80
    cidr_blocks = ["0.0.0.0/0"]
  }
  egress {
    protocol    = "-1"
    from_port   = 0
    to_port     = 0
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Name = "${var.project_name}-alb-sg" }
}

resource "aws_security_group" "ecs_service_sg" {
  name   = "${var.project_name}-ecs-service-sg"
  vpc_id = var.vpc_id
  ingress {
    protocol        = "tcp"
    from_port       = 0
    to_port         = 65535
    security_groups = [aws_security_group.alb_sg.id]
  }
  egress {
    protocol    = "-1"
    from_port   = 0
    to_port     = 0
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Name = "${var.project_name}-ecs-service-sg" }
}

resource "aws_lb" "main" {
  name               = "${var.project_name}-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb_sg.id]
  subnets            = var.public_subnets
  tags               = { Name = "${var.project_name}-alb" }
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  port              = 80
  protocol          = "HTTP"
  default_action {
    type = "fixed-response"
    fixed_response {
      content_type = "text/plain"
      message_body = "Not Found"
      status_code  = "404"
    }
  }
}

# --- VPC Link for API Gateway ---
resource "aws_apigatewayv2_vpc_link" "main" {
  name        = "${var.project_name}-vpc-link"
  subnet_ids  = var.private_subnets
  security_group_ids = [aws_security_group.ecs_service_sg.id]
  tags = { Name = "${var.project_name}-vpc-link" }
}


# --- Helper for creating service definitions ---
module "ecs_service" {
  source = "./service"
  for_each = {
    documents = {
      port        = 8000
      cpu         = 512
      memory      = 1024
      ecr_url     = var.documents_service_ecr_repo_url
      log_group   = aws_cloudwatch_log_group.documents_service.name
      path_pattern = "/documents/*"
      environment_vars = {
        DATABASE_URL = "postgresql://${var.db_username}:${var.db_password}@${var.rds_endpoint}:5432/${var.project_name}"
        S3_BUCKET    = var.s3_documents_bucket
        AWS_REGION   = var.aws_region
        KMS_KEY_ARN  = var.s3_kms_key_arn
        COGNITO_USER_POOL_ID = var.cognito_user_pool_id
        COGNITO_APP_CLIENT_ID = var.cognito_user_pool_client_id
      }
    },
    search = {
      port        = 8001
      cpu         = 256
      memory      = 512
      ecr_url     = var.search_service_ecr_repo_url
      log_group   = aws_cloudwatch_log_group.search_service.name
      path_pattern = "/search/*"
      environment_vars = {
        AWS_REGION   = var.aws_region
        COGNITO_USER_POOL_ID = var.cognito_user_pool_id
        COGNITO_APP_CLIENT_ID = var.cognito_user_pool_client_id
      }
    },
    audit = {
      port        = 8002
      cpu         = 256
      memory      = 512
      ecr_url     = var.audit_service_ecr_repo_url
      log_group   = aws_cloudwatch_log_group.audit_service.name
      path_pattern = "/audit/*"
      environment_vars = {
        AWS_REGION   = var.aws_region
        COGNITO_USER_POOL_ID = var.cognito_user_pool_id
        COGNITO_APP_CLIENT_ID = var.cognito_user_pool_client_id
      }
    }
  }

  project_name                = var.project_name
  service_name                = each.key
  aws_region                  = var.aws_region
  vpc_id                      = var.vpc_id
  private_subnets             = var.private_subnets
  ecs_cluster_id              = aws_ecs_cluster.main.id
  ecs_task_execution_role_arn = var.ecs_task_execution_role_arn
  alb_listener_arn            = aws_lb_listener.http.arn
  ecs_service_sg_id           = aws_security_group.ecs_service_sg.id
  
  container_port              = each.value.port
  container_cpu               = each.value.cpu
  container_memory            = each.value.memory
  container_image_url         = each.value.ecr_url
  container_log_group         = each.value.log_group
  alb_path_pattern            = each.value.path_pattern
  environment_vars            = each.value.environment_vars
}