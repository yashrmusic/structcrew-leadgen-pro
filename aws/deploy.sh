#!/bin/bash
# AWS ECS Deployment Script for StructCrew LeadGen

set -e

# Configuration
AWS_REGION="${AWS_REGION:-us-east-1}"
ECR_REPO="${ECR_REPO:-structcrew-leadgen}"
CLUSTER_NAME="${CLUSTER_NAME:-structcrew-cluster}"
SERVICE_NAME="${SERVICE_NAME:-structcrew-api}"
TASK_FAMILY="${TASK_FAMILY:-structcrew-leadgen}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}=== StructCrew LeadGen AWS Deployment ===${NC}"

# Check AWS CLI
if ! command -v aws &> /dev/null; then
    echo -e "${RED}AWS CLI is not installed${NC}"
    exit 1
fi

# Get AWS account ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo -e "${YELLOW}AWS Account ID: $ACCOUNT_ID${NC}"

# Login to ECR
echo -e "${YELLOW}Logging into ECR...${NC}"
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

# Create ECR repository if it doesn't exist
echo -e "${YELLOW}Creating ECR repository if needed...${NC}"
aws ecr describe-repositories --repository-names $ECR_REPO --region $AWS_REGION || \
    aws ecr create-repository --repository-name $ECR_REPO --region $AWS_REGION

# Build and push API image
echo -e "${YELLOW}Building API Docker image...${NC}"
cd ../api
docker build -t $ECR_REPO:api-latest .
docker tag $ECR_REPO:api-latest $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPO:api-latest
echo -e "${YELLOW}Pushing API image to ECR...${NC}"
docker push $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPO:api-latest
cd ..

# Build and push Frontend image
echo -e "${YELLOW}Building Frontend Docker image...${NC}"
cd frontend
docker build -t $ECR_REPO:frontend-latest .
docker tag $ECR_REPO:frontend-latest $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPO:frontend-latest
echo -e "${YELLOW}Pushing Frontend image to ECR...${NC}"
docker push $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPO:frontend-latest
cd ..

# Update task definition with actual values
echo -e "${YELLOW}Updating task definition...${NC}"
sed -i "s/YOUR_ACCOUNT_ID/$ACCOUNT_ID/g" aws/task-definition.json
sed -i "s/YOUR_REGION/$AWS_REGION/g" aws/task-definition.json

# Register new task definition
echo -e "${YELLOW}Registering task definition...${NC}"
aws ecs register-task-definition --cli-input-json file://aws/task-definition.json --region $AWS_REGION

# Update ECS service
echo -e "${YELLOW}Updating ECS service...${NC}"
aws ecs update-service \
    --cluster $CLUSTER_NAME \
    --service $SERVICE_NAME \
    --task-definition $TASK_FAMILY \
    --force-new-deployment \
    --region $AWS_REGION

echo -e "${GREEN}=== Deployment Complete ===${NC}"
echo -e "${GREEN}Check your ECS service status in AWS Console${NC}"
