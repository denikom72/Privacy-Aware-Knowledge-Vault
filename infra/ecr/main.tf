resource "aws_ecr_repository" "documents_service" {
  name                 = "${var.project_name}/documents_service"
  image_tag_mutability = "MUTABLE"
  image_scanning_configuration {
    scan_on_push = true
  }
  tags = { Name = "${var.project_name}-documents-service-ecr" }
}

resource "aws_ecr_repository" "search_service" {
  name                 = "${var.project_name}/search_service"
  image_tag_mutability = "MUTABLE"
  image_scanning_configuration {
    scan_on_push = true
  }
  tags = { Name = "${var.project_name}-search-service-ecr" }
}

resource "aws_ecr_repository" "audit_service" {
  name                 = "${var.project_name}/audit_service"
  image_tag_mutability = "MUTABLE"
  image_scanning_configuration {
    scan_on_push = true
  }
  tags = { Name = "${var.project_name}-audit-service-ecr" }
}