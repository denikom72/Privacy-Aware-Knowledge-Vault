# AWS Deployment Handbook for Privacy Aware Vault

This handbook provides a comprehensive guide to deploying the Privacy Aware Vault microservices and frontend application to AWS. It covers both a manual deployment process and a more robust, automated CI/CD workflow using GitHub Actions.

## Table of Contents

1.  [Architecture Overview](#1-architecture-overview)
2.  [Prerequisites](#2-prerequisites)
3.  [Part 1: Infrastructure Provisioning with Terraform](#3-part-1-infrastructure-provisioning-with-terraform)
4.  [Part 2: Backend Deployment](#4-part-2-backend-deployment)
    *   [Option A: Manual Deployment](#41-option-a-manual-deployment)
    *   [Option B: Automated Deployment with CI/CD (Recommended)](#42-option-b-automated-deployment-with-cicd-recommended)
5.  [Part 3: Database Schema Initialization](#5-part-3-database-schema-initialization)
6.  [Part 4: Frontend Deployment](#6-part-4-frontend-deployment)
7.  [Verification and Cleanup](#7-verification-and-cleanup)

---

## 1. Architecture Overview

The architecture consists of three backend microservices (`documents`, `search`, `audit`) running as separate containers in AWS ECS Fargate. An Application Load Balancer (ALB) routes traffic to the correct service based on the URL path. An API Gateway acts as the public entry point, handling authentication via Cognito. Data is stored in Amazon RDS (PostgreSQL) and Amazon S3.

## 2. Prerequisites

*   **AWS CLI v2:** Configured with credentials (`aws configure`).
*   **Terraform >= 1.4:** For infrastructure provisioning.
*   **Docker:** For building container images.
*   **Git & GitHub:** For version control and CI/CD.

---

## 3. Part 1: Infrastructure Provisioning with Terraform

This step provisions all the necessary AWS resources (VPC, ECR, ECS, RDS, Cognito, S3, etc.).

1.  **Navigate to the `infra` directory:**
    ```bash
    cd infra
    ```

2.  **Initialize Terraform:**
    This downloads the required providers.
    ```bash
    terraform init
    ```

3.  **Create a `terraform.tfvars` file:**
    Create this file in the `infra/` directory and populate it with the required variables. **Do not commit this file to version control.**
    ```tfvars
    # infra/terraform.tfvars

    aws_region              = "eu-central-1"
    project_name            = "privacyvault"
    db_password             = "YourSecureDatabasePassword"
    cognito_domain_prefix   = "privacyvault-unique-domain-12345" # Must be globally unique
    ```

4.  **Plan and Apply:**
    Review the plan and apply it to create the resources.
    ```bash
    terraform plan -out=tfplan
    terraform apply "tfplan"
    ```
    This process will take several minutes. Note the outputs, especially the `api_gateway_url`, `cognito_user_pool_id`, and `cognito_user_pool_client_id`.

---

## 4. Part 2: Backend Deployment

After the infrastructure is ready, you need to build the Docker images for your microservices and push them to the ECR repositories created by Terraform.

### 4.1. Option A: Manual Deployment

This approach is useful for testing or initial setup.

1.  **Get ECR Repository URLs:**
    Find the repository URLs from the Terraform output or the AWS ECR console. They will look like:
    *   `<account_id>.dkr.ecr.<region>.amazonaws.com/privacyvault/documents_service`
    *   `<account_id>.dkr.ecr.<region>.amazonaws.com/privacyvault/search_service`
    *   `<account_id>.dkr.ecr.<region>.amazonaws.com/privacyvault/audit_service`

2.  **Log in to AWS ECR:**
    Replace `<region>` with your AWS region.
    ```bash
    aws ecr get-login-password --region eu-central-1 | docker login --username AWS --password-stdin $(aws sts get-caller-identity --query Account --output text).dkr.ecr.eu-central-1.amazonaws.com
    ```

3.  **Build, Tag, and Push Each Service:**
    Run these commands from the project's root directory. Replace `<ecr_repo_url>` with the corresponding URL from step 1.

    *   **Documents Service:**
        ```bash
        DOC_ECR_URL=<ecr_repo_url_for_documents_service>
        docker build -t $DOC_ECR_URL:latest ./backend/documents_service
        docker push $DOC_ECR_URL:latest
        ```

    *   **Search Service:**
        ```bash
        SEARCH_ECR_URL=<ecr_repo_url_for_search_service>
        docker build -t $SEARCH_ECR_URL:latest ./backend/search_service
        docker push $SEARCH_ECR_URL:latest
        ```

    *   **Audit Service:**
        ```bash
        AUDIT_ECR_URL=<ecr_repo_url_for_audit_service>
        docker build -t $AUDIT_ECR_URL:latest ./backend/audit_service
        docker push $AUDIT_ECR_URL:latest
        ```

4.  **Restart ECS Services:**
    After pushing the new images, go to the AWS ECS console, select your cluster, and restart the services. This will force them to pull the new `latest` image.

### 4.2. Option B: Automated Deployment with CI/CD (Recommended)

This method uses the provided GitHub Actions workflow to automate the build and push process.

**Prerequisites (One-time Setup):**

1.  **Create an IAM Role for GitHub Actions:**
    *   In the AWS IAM console, create a new role.
    *   Select "Web identity" and choose "GitHub" as the identity provider.
    *   Audience: `sts.amazonaws.com`
    *   Organization: Your GitHub organization/username.
    *   Repository: Your repository name.
    *   Attach permissions that allow pushing to ECR (e.g., `AmazonEC2ContainerRegistryPowerUser`) and also permissions for S3 (`s3:PutObject`, `s3:GetObject`, `s3:DeleteObject`, `s3:ListBucket`) and KMS (`kms:Encrypt`, `kms:Decrypt`, `kms:GenerateDataKey*`, `kms:DescribeKey`) if the workflow needs to interact with these resources directly.
    *   Name the role `GitHubActionsDeployRole`. Note its ARN.

2.  **Create GitHub Repository Secrets:**
    *   In your GitHub repository, go to `Settings > Secrets and variables > Actions`.
    *   Create the following secrets:
        *   `AWS_ACCOUNT_ID`: Your 12-digit AWS account ID.
        *   `AWS_REGION`: The AWS region you are deploying to (e.g., `eu-central-1`).
        *   `PROJECT_NAME`: The project name prefix used in Terraform (e.g., `privacyvault`).

**Deployment Workflow:**

1.  **Commit and Push Your Code:**
    Ensure your latest code is pushed to your GitHub repository.

2.  **Run the GitHub Action:**
    *   Go to the "Actions" tab in your GitHub repository.
    *   Select the "Deploy Backend Service to ECR" workflow.
    *   Click "Run workflow".
    *   Choose the service you want to deploy from the dropdown menu (`documents_service`, `search_service`, or `audit_service`).
    *   Enter an image tag (e.g., `latest` or `v1.0.1`).
    *   Click "Run workflow".

The action will automatically build the Docker image for the selected service and push it to the correct ECR repository.

3.  **Restart the ECS Service:**
    As with the manual process, you need to restart the specific ECS service in the AWS console to make it pull the newly pushed image. (This step can also be automated in the CI/CD pipeline by adding a step to use the AWS CLI to update the ECS service).

---

## 5. Part 3: Database Schema Initialization

Terraform creates the RDS database, but not the tables within it. You must initialize the schema manually.

1.  **Get RDS Endpoint:**
    Find the `rds_endpoint` value from the `terraform output` command.

2.  **Connect to the Database:**
    Use a PostgreSQL client (e.g., `psql`, DBeaver) to connect to the RDS instance.
    *   **Host:** The RDS endpoint from the step above.
    *   **Database:** `privacyvault`
    *   **Username:** `pvadmin` (or what you set in `terraform.tfvars`)
    *   **Password:** The secure password you set in `terraform.tfvars`.

3.  **Run the SQL Script:**
    Execute the following SQL to create the `documents` table.
    ```sql
    CREATE EXTENSION IF NOT EXISTS pgcrypto;

    CREATE TABLE documents (
        document_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        owner_id TEXT NOT NULL,
        title TEXT,
        uploaded_at TIMESTAMPTZ DEFAULT now(),
        status TEXT DEFAULT 'uploaded',
        allowed_roles TEXT[],
        department TEXT,
        tags TEXT[],
        s3_path TEXT,
        checksum TEXT UNIQUE,
        metadata JSONB
    );

    CREATE INDEX idx_documents_owner_id ON documents(owner_id);
    CREATE INDEX idx_documents_allowed_roles ON documents USING GIN(allowed_roles);
    CREATE INDEX idx_documents_department ON documents(department);
    ```

---

## 6. Part 4: Frontend Deployment

The Next.js frontend can be deployed in several ways:

*   **Static Hosting (S3 + CloudFront):** For purely static Next.js exports, build the app (`npm run build && npm run export`) and upload the `out/` directory to an S3 bucket, then serve via CloudFront.
*   **Server-side Rendering (SSR) on Fargate:** Deploy the Next.js application as a Node.js server on ECS Fargate, similar to the backend services. This is required if you use SSR or API routes within Next.js.

For this project, we will assume static hosting for simplicity, with the frontend making direct API calls to the API Gateway endpoint.

1.  **Build the frontend:**
    ```bash
    cd frontend
    npm install
    npm run build
    # If using static export:
    # npm run export
    ```

2.  **Upload to S3 (if static):**
    Create an S3 bucket (e.g., `privacyvault-frontend-YOUR_AWS_ACCOUNT_ID`) and upload the build output.

---

## 7. Verification and Cleanup

*   **Verification:** Use the `api_gateway_url` from the Terraform output to test your endpoints (e.g., `https://<id>.execute-api.eu-central-1.amazonaws.com/documents/health`). Ensure you include a valid JWT in the `Authorization: Bearer <token>` header for protected endpoints.
*   **Cleanup:** To avoid ongoing costs, destroy the infrastructure when you are done.
    ```bash
    cd infra
    terraform destroy
    ```

**Important:** Manually empty S3 buckets before running `terraform destroy` if they contain objects, as Terraform cannot delete non-empty buckets by default.
