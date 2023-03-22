output "documents_service_ecr_repo_url" {
  description = "The URL of the ECR repository for the documents service."
  value       = aws_ecr_repository.documents_service.repository_url
}

output "search_service_ecr_repo_url" {
  description = "The URL of the ECR repository for the search service."
  value       = aws_ecr_repository.search_service.repository_url
}

output "audit_service_ecr_repo_url" {
  description = "The URL of the ECR repository for the audit service."
  value       = aws_ecr_repository.audit_service.repository_url
}