# Privacy Aware Vault – README with Requirements

**An AWS cloud-native, microservice-oriented, and AI-enhanced system for secure, attribute-based data management.**

## Requirements

### Purpose

Privacy Aware Vault is an AWS cloud-native, microservice and AI-based system that allows secure storage, AI-driven semantic enrichment, and attribute-based access control (ABAC) for sensitive documents and data. The system uses AI to extract metadata, classify content, enable semantic search, and support RAG-based queries while enforcing strict ABAC via Cognito/JWT + resource attributes.

### Functional Requirements

1. **Document lifecycle**: Upload, store, retrieve, update metadata, quarantine, delete (soft delete + purge lifecycle).
2. **AI enrichment**: Extract text (OCR), auto-tagging (classification), entity recognition, PII detection, and redaction suggestions.
3. **Search & RAG**: Full-text search with semantic vector search; optional RAG interface exposing only authorized content.
4. **ABAC enforcement**: Access based on JWT claims and resource attributes (allowed_roles[], department, clearance). Default deny (fail-closed).
5. **Authentication & Authorization**: Cognito User Pool issues JWTs containing roles/groups and custom attributes. API Gateway validates tokens.
6. **Audit & Compliance**: Immutable logs of all access decisions and policy changes; exportable to S3/Glacier.
7. **Multitenancy**: Single-tenant and tenant-isolated deployments.
8. **Operational**: Secrets in Secrets Manager, encryption via KMS, monitoring via CloudWatch, alerts for critical metrics.

### Non-Functional Requirements

* **Security**: TLS everywhere, secrets never in code, least privilege IAM, automated secret rotation.
* **Scalability**: Horizontally scalable (ECS Fargate), search supports sharding.
* **Reliability**: RDS snapshot backups, ECS & ALB health checks, auto-restart, SLA for read endpoints: 99.5%.
* **Performance**: Metadata queries P95 < 300ms; search P95 < 500ms for up to 100k documents.
* **Maintainability**: IaC via Terraform; CI/CD pipelines for infra and app; auditable policy changes.

### Data Model (minimal)

* **documents** table (Postgres)

  * `document_id UUID PK`
  * `owner_id TEXT`
  * `title TEXT`
  * `uploaded_at TIMESTAMPTZ`
  * `status TEXT` (uploaded, processed, quarantined, deleted)
  * `allowed_roles TEXT[]` (ABAC)
  * `department TEXT`
  * `tags TEXT[]`
  * `s3_path TEXT`
  * `checksum TEXT`
  * `metadata JSONB`

### Operational Requirements

* Terraform remote state stored in S3 with DynamoDB locking.
* GitHub Actions (or equivalent) for CI/CD with least-privilege deploy keys.
* Postman or curl examples for verification.

---

# README

This repository contains documentation and setup instructions for deploying **Privacy Aware Vault**, an AWS cloud-native, microservice and AI-enabled system that enforces ABAC on sensitive data. The **full step-by-step architecture and deployment tutorial** (with Terraform, CI/CD, operational runbook, AI service integration) is provided in the **Architect Tutor Canvas**.

## Quick Start (summary)

1. Install required tools: AWS CLI v2, Terraform >=1.4, Docker, Git.
2. Configure AWS credentials: `aws configure`.
3. Initialize infrastructure: `cd infra && terraform init && terraform plan -out=tfplan && terraform apply tfplan` (see Architect Tutor Canvas for variables and secrets steps).
4. Build and push images: `docker build -t vault-backend .`, login to ECR and push (Tutor has exact commands).
5. Run app CI/CD: Push to `main` branch to trigger GitHub Actions (backend, infra, AI services).

## Where to Find Details

* **Architect Tutor Canvas** — Complete step-by-step cloud + AI architecture, Terraform modules, IAM/ABAC policies, CI/CD workflows, DB schema, and operational runbook.

---

# Terraform – Module Overview (Structure Only)

(Full implementations are in the Architect Tutor Canvas.)

```
terraform/
  main.tf
  variables.tf
  outputs.tf
  networking/
    vpc.tf
  ecr/
    repo.tf
  ecs/
    cluster.tf
    task.tf
    service.tf
  rds/
    db.tf
  cognito/
    pool.tf
  apigw/
    gateway.tf
  iam/
    roles.tf
    policies.tf
```

---
Swagger for microservices on AWS:

   * FastAPI's Built-in Swagger: Each FastAPI microservice automatically generates OpenAPI
     (Swagger) documentation at /docs and /redoc endpoints.
   * API Gateway Integration: As detailed in AWS_DEPLOYMENT.md, you would configure API
     Gateway to route requests to your ECS services. To expose Swagger for each service, you
     would create specific API Gateway resources and methods that proxy requests to the /docs
     path of your running microservice. For example,
     https://YOUR_API_GATEWAY_URL/prod/documents/docs would show the Swagger UI for the
     documents_service. This allows you to access the documentation for each microservice
     through a unified API Gateway endpoint.

  You can now follow the instructions in LOCAL_SETUP.md to run the backend and frontend
  locally using Docker Compose, and AWS_DEPLOYMENT.md for deploying to AWS.


