# Privacy Aware Vault - AWS Microservice Deployment Guide
## Two Approaches: EC2 Virtual Machines vs ECS Containers

## Approach 1: EC2 Virtual Machines (Traditional)

### Step 1: Create VPC and Networking
```bash
# Create VPC
aws ec2 create-vpc --cidr-block 10.0.0.0/16 --tag-specifications 'ResourceType=vpc,Tags=[{Key=Name,Value=privacyvault-vpc}]'

# Create Subnets
aws ec2 create-subnet --vpc-id vpc-xxx --cidr-block 10.0.1.0/24 --availability-zone eu-central-1a --tag-specifications 'ResourceType=subnet,Tags=[{Key=Name,Value=public-subnet-1}]'
aws ec2 create-subnet --vpc-id vpc-xxx --cidr-block 10.0.2.0/24 --availability-zone eu-central-1b --tag-specifications 'ResourceType=subnet,Tags=[{Key=Name,Value=public-subnet-2}]'

# Create Internet Gateway
aws ec2 create-internet-gateway --tag-specifications 'ResourceType=internet-gateway,Tags=[{Key=Name,Value=privacyvault-igw}]'
aws ec2 attach-internet-gateway --internet-gateway-id igw-xxx --vpc-id vpc-xxx

# Create Route Table
aws ec2 create-route-table --vpc-id vpc-xxx --tag-specifications 'ResourceType=route-table,Tags=[{Key=Name,Value=public-rt}]'
aws ec2 create-route --route-table-id rtb-xxx --destination-cidr-block 0.0.0.0/0 --gateway-id igw-xxx
```

### Step 2: Create Security Groups
```bash
# ALB Security Group
aws ec2 create-security-group --group-name privacyvault-alb-sg --description "ALB Security Group" --vpc-id vpc-xxx
aws ec2 authorize-security-group-ingress --group-id sg-xxx --protocol tcp --port 80 --cidr 0.0.0.0/0
aws ec2 authorize-security-group-ingress --group-id sg-xxx --protocol tcp --port 443 --cidr 0.0.0.0/0

# EC2 Security Group
aws ec2 create-security-group --group-name privacyvault-ec2-sg --description "EC2 Security Group" --vpc-id vpc-xxx
aws ec2 authorize-security-group-ingress --group-id sg-yyy --protocol tcp --port 8080 --source-group sg-xxx
aws ec2 authorize-security-group-ingress --group-id sg-yyy --protocol tcp --port 22 --cidr 0.0.0.0/0

# RDS Security Group
aws ec2 create-security-group --group-name privacyvault-rds-sg --description "RDS Security Group" --vpc-id vpc-xxx
aws ec2 authorize-security-group-ingress --group-id sg-zzz --protocol tcp --port 5432 --source-group sg-yyy
```

### Step 3: Create RDS PostgreSQL Database
```bash
# Create DB Subnet Group
aws rds create-db-subnet-group \
    --db-subnet-group-name privacyvault-db-subnet \
    --db-subnet-group-description "Privacy Vault DB subnet group" \
    --subnet-ids subnet-xxx subnet-yyy

# Create RDS Instance
aws rds create-db-instance \
    --db-instance-identifier privacyvault-db \
    --db-instance-class db.t3.micro \
    --engine postgres \
    --engine-version 15.4 \
    --master-username pvadmin \
    --master-user-password "SecurePassword123!" \
    --allocated-storage 20 \
    --db-subnet-group-name privacyvault-db-subnet \
    --vpc-security-group-ids sg-zzz \
    --publicly-accessible false \
    --backup-retention-period 7
```

### Step 4: Create S3 Bucket for Documents
```bash
aws s3api create-bucket \
    --bucket privacyvault-documents-$(aws sts get-caller-identity --query Account --output text) \
    --region eu-central-1 \
    --create-bucket-configuration LocationConstraint=eu-central-1

# Enable versioning
aws s3api put-bucket-versioning \
    --bucket privacyvault-documents-xxx \
    --versioning-configuration Status=Enabled
```

### Step 5: Create Application Load Balancer
```bash
# Create ALB
aws elbv2 create-load-balancer \
    --name privacyvault-alb \
    --subnets subnet-xxx subnet-yyy \
    --security-groups sg-xxx \
    --scheme internet-facing \
    --type application

# Create Target Group
aws elbv2 create-target-group \
    --name privacyvault-backend-tg \
    --protocol HTTP \
    --port 8080 \
    --vpc-id vpc-xxx \
    --health-check-path /actuator/health \
    --health-check-interval-seconds 30

# Create Listener
aws elbv2 create-listener \
    --load-balancer-arn arn:aws:elasticloadbalancing:eu-central-1:xxx:loadbalancer/app/privacyvault-alb/xxx \
    --protocol HTTP \
    --port 80 \
    --default-actions Type=forward,TargetGroupArn=arn:aws:elasticloadbalancing:eu-central-1:xxx:targetgroup/privacyvault-backend-tg/xxx
```

### Step 6: Launch EC2 Instances for Microservices
```bash
# Get latest Amazon Linux 2 AMI
AMI_ID=$(aws ec2 describe-images \
    --owners amazon \
    --filters "Name=name,Values=amzn2-ami-hvm-2.0.????????-x86_64-gp2" "Name=state,Values=available" \
    --query 'Images[0].ImageId' \
    --output text)

# Create IAM Role for EC2
aws iam create-role \
    --role-name PrivacyVaultEC2Role \
    --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ec2.amazonaws.com"},"Action":"sts:AssumeRole"}]}'

# Attach policies
aws iam attach-role-policy \
    --role-name PrivacyVaultEC2Role \
    --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess

aws iam attach-role-policy \
    --role-name PrivacyVaultEC2Role \
    --policy-arn arn:aws:iam::aws:policy/CloudWatchFullAccess

# Create Instance Profile
aws iam create-instance-profile \
    --instance-profile-name PrivacyVaultEC2Profile

aws iam add-role-to-instance-profile \
    --instance-profile-name PrivacyVaultEC2Profile \
    --role-name PrivacyVaultEC2Role

# Launch EC2 Instance
aws ec2 run-instances \
    --image-id $AMI_ID \
    --count 1 \
    --instance-type t3.micro \
    --key-name your-key-pair \
    --security-group-ids sg-yyy \
    --subnet-id subnet-xxx \
    --iam-instance-profile Name=PrivacyVaultEC2Profile \
    --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=privacyvault-backend}]'

# Register instance with ALB
aws elbv2 register-targets \
    --target-group-arn arn:aws:elasticloadbalancing:eu-central-1:xxx:targetgroup/privacyvault-backend-tg/xxx \
    --targets Id=i-xxx,Port=8080
```

### Step 7: Install and Configure Application on EC2
```bash
# SSH to EC2 instance
ssh -i your-key.pem ec2-user@your-instance-ip

# On EC2 instance - install Java, application
sudo yum update -y
sudo amazon-linux-extras enable corretto8
sudo yum install java-1.8.0-amazon-corretto-devel -y

# Create application directory
sudo mkdir /opt/privacyvault
sudo chown ec2-user:ec2-user /opt/privacyvault

# Download your application JAR (from S3, GitHub, etc.)
wget -O /opt/privacyvault/app.jar https://your-artifact-repository/app.jar

# Create systemd service
sudo tee /etc/systemd/system/privacyvault.service > /dev/null <<EOF
[Unit]
Description=Privacy Vault Backend Service
After=network.target

[Service]
Type=simple
User=ec2-user
WorkingDirectory=/opt/privacyvault
ExecStart=/usr/bin/java -jar app.jar
Restart=always
Environment=SPRING_PROFILES_ACTIVE=prod
Environment=DB_URL=jdbc:postgresql://your-db-endpoint:5432/privacyvault
Environment=DB_USERNAME=pvadmin
Environment=DB_PASSWORD=SecurePassword123!
Environment=S3_BUCKET=privacyvault-documents-xxx

[Install]
WantedBy=multi-user.target
EOF

# Start service
sudo systemctl daemon-reload
sudo systemctl enable privacyvault.service
sudo systemctl start privacyvault.service
```

### Step 8: Create Cognito User Pool
```bash
# Create User Pool
aws cognito-idp create-user-pool \
    --pool-name privacyvault-user-pool \
    --auto-verified-attributes email \
    --username-attributes email \
    --policies 'PasswordPolicy={MinimumLength=8,RequireUppercase=true,RequireLowercase=true,RequireNumbers=true,RequireSymbols=true}'

# Create User Pool Client
aws cognito-idp create-user-pool-client \
    --user-pool-id eu-central-1_xxx \
    --client-name privacyvault-client \
    --explicit-auth-flows ALLOW_USER_PASSWORD_AUTH ALLOW_REFRESH_TOKEN_AUTH \
    --allowed-o-auth-flows-user-pool-client \
    --allowed-o-auth-flows code \
    --allowed-o-auth-scopes phone email openid profile \
    --callback-urls "https://your-alb-dns.amazonaws.com/login/oauth2/code/cognito" \
    --logout-urls "https://your-alb-dns.amazonaws.com/logout"
```

---

## Approach 2: ECS Containers (Modern Microservices)

### Step 1: Create ECR Repository
```bash
# Create ECR repository
aws ecr create-repository \
    --repository-name privacyvault/backend \
    --image-scanning-configuration scanOnPush=true

# Get login password and login
aws ecr get-login-password --region eu-central-1 | docker login --username AWS --password-stdin $(aws sts get-caller-identity --query Account --output text).dkr.ecr.eu-central-1.amazonaws.com
```

### Step 2: Build and Push Docker Image
```dockerfile
# Dockerfile
FROM openjdk:8-jre-alpine
WORKDIR /app
COPY target/app.jar app.jar
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "app.jar"]
```

```bash
# Build image
docker build -t privacyvault/backend:latest .

# Tag and push to ECR
docker tag privacyvault/backend:latest $(aws sts get-caller-identity --query Account --output text).dkr.ecr.eu-central-1.amazonaws.com/privacyvault/backend:latest
docker push $(aws sts get-caller-identity --query Account --output text).dkr.ecr.eu-central-1.amazonaws.com/privacyvault/backend:latest
```

### Step 3: Create ECS Cluster
```bash
# Create ECS Cluster
aws ecs create-cluster --cluster-name privacyvault-cluster

# Create Task Execution Role
aws iam create-role \
    --role-name ecsTaskExecutionRole \
    --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ecs-tasks.amazonaws.com"},"Action":"sts:AssumeRole"}]}'

aws iam attach-role-policy \
    --role-name ecsTaskExecutionRole \
    --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
```

### Step 4: Create Task Definition
```json
{
  "family": "privacyvault-backend",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "256",
  "memory": "512",
  "executionRoleArn": "arn:aws:iam::xxx:role/ecsTaskExecutionRole",
  "containerDefinitions": [
    {
      "name": "backend",
      "image": "xxx.dkr.ecr.eu-central-1.amazonaws.com/privacyvault/backend:latest",
      "portMappings": [
        {
          "containerPort": 8080,
          "hostPort": 8080,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "SPRING_PROFILES_ACTIVE",
          "value": "prod"
        }
      ],
      "secrets": [
        {
          "name": "DB_PASSWORD",
          "valueFrom": "arn:aws:secretsmanager:eu-central-1:xxx:secret:privacyvault/db/credentials-xxx"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/privacyvault-backend",
          "awslogs-region": "eu-central-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

```bash
# Register task definition
aws ecs register-task-definition --cli-input-json file://task-definition.json

# Create CloudWatch log group
aws logs create-log-group --log-group-name /ecs/privacyvault-backend
```

### Step 5: Create ECS Service
```bash
# Create ECS Service
aws ecs create-service \
    --cluster privacyvault-cluster \
    --service-name privacyvault-backend-service \
    --task-definition privacyvault-backend:1 \
    --desired-count 2 \
    --launch-type FARGATE \
    --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx,subnet-yyy],securityGroups=[sg-yyy],assignPublicIp=ENABLED}" \
    --load-balancers "targetGroupArn=arn:aws:elasticloadbalancing:eu-central-1:xxx:targetgroup/privacyvault-backend-tg/xxx,containerName=backend,containerPort=8080"
```

### Step 6: Configure Auto Scaling
```bash
# Configure Auto Scaling
aws application-autoscaling register-scalable-target \
    --service-namespace ecs \
    --scalable-dimension ecs:service:DesiredCount \
    --resource-id service/privacyvault-cluster/privacyvault-backend-service \
    --min-capacity 1 \
    --max-capacity 5

# Create scaling policy
aws application-autoscaling put-scaling-policy \
    --service-namespace ecs \
    --scalable-dimension ecs:service:DesiredCount \
    --resource-id service/privacyvault-cluster/privacyvault-backend-service \
    --policy-name cpu-scaling-policy \
    --policy-type TargetTrackingScaling \
    --target-tracking-scaling-policy-configuration '{"TargetValue":70.0,"PredefinedMetricSpecification":{"PredefinedMetricType":"ECSServiceAverageCPUUtilization"},"ScaleOutCooldown":60,"ScaleInCooldown":60}'
```

---

## Database Setup (Both Approaches)

### Initialize Database Schema
```sql
-- Connect to RDS and run this SQL
CREATE DATABASE privacyvault;

\c privacyvault;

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
    checksum TEXT,
    metadata JSONB
);

CREATE INDEX idx_documents_owner_id ON documents(owner_id);
CREATE INDEX idx_documents_allowed_roles ON documents USING GIN(allowed_roles);
CREATE INDEX idx_documents_department ON documents(department);

-- Insert test data
INSERT INTO documents (owner_id, title, allowed_roles, department, tags) VALUES
('user1', 'HR Policy', '{"hr", "admin"}', 'hr', '{"policy"}'),
('user2', 'Engineering Doc', '{"engineering", "admin"}', 'engineering', '{"technical"}');
```

---

## Application Configuration

### Spring Boot Application Properties
```yaml
# application-prod.yml
server:
  port: 8080

spring:
  datasource:
    url: jdbc:postgresql://your-rds-endpoint:5432/privacyvault
    username: pvadmin
    password: ${DB_PASSWORD}
    hikari:
      maximum-pool-size: 10
  
  jpa:
    hibernate:
      ddl-auto: validate
    properties:
      hibernate:
        dialect: org.hibernate.dialect.PostgreSQLDialect

  servlet:
    multipart:
      max-file-size: 50MB
      max-request-size: 50MB

aws:
  s3:
    bucket: privacyvault-documents-xxx
  region: eu-central-1

security:
  oauth2:
    client:
      registration:
        cognito:
          client-id: your-cognito-client-id
          client-secret: your-cognito-client-secret
          scope: openid,profile,email
          authorization-grant-type: authorization_code
          redirect-uri: https://your-alb-dns/login/oauth2/code/cognito
      provider:
        cognito:
          authorization-uri: https://your-cognito-domain.auth.eu-central-1.amazoncognito.com/oauth2/authorize
          token-uri: https://your-cognito-domain.auth.eu-central-1.amazoncognito.com/oauth2/token
          user-info-uri: https://your-cognito-domain.auth.eu-central-1.amazoncognito.com/oauth2/userInfo
          jwk-set-uri: https://cognito-idp.eu-central-1.amazonaws.com/your-user-pool-id/.well-known/jwks.json
```

---

## Verification Steps

### Test the Deployment
```bash
# Get ALB DNS name
ALB_DNS=$(aws elbv2 describe-load-balancers --names privacyvault-alb --query 'LoadBalancers[0].DNSName' --output text)

# Test health endpoint
curl http://$ALB_DNS/actuator/health

# Create test user in Cognito
aws cognito-idp admin-create-user \
    --user-pool-id eu-central-1_xxx \
    --username test@example.com \
    --temporary-password "TempPass123!" \
    --message-action SUPPRESS

# Set permanent password
aws cognito-idp admin-set-user-password \
    --user-pool-id eu-central-1_xxx \
    --username test@example.com \
    --password "SecurePass123!" \
    --permanent
```

### Monitor Services
```bash
# Check ECS services
aws ecs describe-services --cluster privacyvault-cluster --services privacyvault-backend-service

# Check ALB target health
aws elbv2 describe-target-health --target-group-arn arn:aws:elasticloadbalancing:eu-central-1:xxx:targetgroup/privacyvault-backend-tg/xxx

# View application logs
aws logs tail /ecs/privacyvault-backend --follow
```

This gives you two complete approaches - traditional EC2 VMs for simplicity or modern ECS containers for scalability. 
