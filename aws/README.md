# AWS Deployment Guide for StructCrew LeadGen

## Prerequisites

1. AWS CLI installed and configured
2. Docker installed
3. AWS account with appropriate permissions

## Quick Start

### 1. Set Environment Variables

```bash
export AWS_REGION=us-east-1
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
```

### 2. Setup Infrastructure (First Time Only)

```bash
cd aws
chmod +x setup-infrastructure.sh
./setup-infrastructure.sh
```

This creates:
- VPC with 2 subnets
- ECS Cluster
- RDS PostgreSQL database
- Application Load Balancer
- Security Groups
- Secrets Manager entries

### 3. Configure Secrets

Add your API keys to AWS Secrets Manager:

```bash
# Groq API Key
aws secretsmanager create-secret \
    --name structcrew/groq-key \
    --secret-string "your-groq-api-key"

# Brevo SMTP credentials
aws secretsmanager create-secret \
    --name structcrew/brevo-user \
    --secret-string "your-brevo-smtp-user"

aws secretsmanager create-secret \
    --name structcrew/brevo-pass \
    --secret-string "your-brevo-smtp-password"
```

### 4. Deploy Application

```bash
chmod +x deploy.sh
./deploy.sh
```

## Architecture

```
┌─────────────┐
│   Route 53  │
└──────┬──────┘
       │
┌──────▼──────┐
│  CloudFront │ (Optional - for HTTPS)
└──────┬──────┘
       │
┌──────▼──────┐
│     ALB     │ Application Load Balancer
└──────┬──────┘
       │
┌──────▼──────┐
│    ECS      │ Fargate containers
│   (API)     │
└──────┬──────┘
       │
┌──────▼──────┐
│     RDS     │ PostgreSQL
└─────────────┘
```

## Cost Estimation (Monthly)

- **ECS Fargate** (1 task): ~$15-30
- **RDS PostgreSQL** (db.t3.micro): ~$15
- **ALB**: ~$20
- **Data Transfer**: ~$5-10
- **Total**: ~$55-75/month

## Monitoring

View logs in CloudWatch:
```bash
aws logs tail /ecs/structcrew-leadgen --follow
```

## Troubleshooting

### Service Won't Start
1. Check task definition in ECS console
2. Verify secrets are accessible
3. Check CloudWatch logs

### Database Connection Issues
1. Verify RDS security group allows ECS tasks
2. Check DATABASE_URL format

### Image Pull Errors
1. Verify ECR login: `aws ecr get-login-password`
2. Check image exists in ECR
