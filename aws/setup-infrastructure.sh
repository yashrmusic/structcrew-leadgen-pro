#!/bin/bash
# AWS Infrastructure Setup Script for StructCrew LeadGen

set -e

AWS_REGION="${AWS_REGION:-us-east-1}"
CLUSTER_NAME="${CLUSTER_NAME:-structcrew-cluster}"
SERVICE_NAME="${SERVICE_NAME:-structcrew-api}"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}=== StructCrew LeadGen AWS Infrastructure Setup ===${NC}"

# Get AWS account ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo -e "${YELLOW}AWS Account ID: $ACCOUNT_ID${NC}"

# 1. Create ECS Cluster
echo -e "${YELLOW}Creating ECS Cluster...${NC}"
aws ecs create-cluster --cluster-name $CLUSTER_NAME --region $AWS_REGION || echo "Cluster already exists"

# 2. Create VPC and Subnets (if needed)
echo -e "${YELLOW}Creating VPC...${NC}"
VPC_ID=$(aws ec2 create-vpc --cidr-block 10.0.0.0/16 --query 'Vpc.VpcId' --output text)
aws ec2 modify-vpc-attribute --vpc-id $VPC_ID --enable-dns-hostnames
aws ec2 create-tags --resources $VPC_ID --tags Key=Name,Value=structcrew-vpc

echo -e "${YELLOW}Creating Subnets...${NC}"
SUBNET1=$(aws ec2 create-subnet --vpc-id $VPC_ID --cidr-block 10.0.1.0/24 --availability-zone ${AWS_REGION}a --query 'Subnet.SubnetId' --output text)
SUBNET2=$(aws ec2 create-subnet --vpc-id $VPC_ID --cidr-block 10.0.2.0/24 --availability-zone ${AWS_REGION}b --query 'Subnet.SubnetId' --output text)

# 3. Create Internet Gateway
echo -e "${YELLOW}Creating Internet Gateway...${NC}"
IGW=$(aws ec2 create-internet-gateway --query 'InternetGateway.InternetGatewayId' --output text)
aws ec2 attach-internet-gateway --internet-gateway-id $IGW --vpc-id $VPC_ID

# 4. Create Route Table
echo -e "${YELLOW}Creating Route Table...${NC}"
RTB=$(aws ec2 create-route-table --vpc-id $VPC_ID --query 'RouteTable.RouteTableId' --output text)
aws ec2 create-route --route-table-id $RTB --destination-cidr-block 0.0.0.0/0 --gateway-id $IGW
aws ec2 associate-route-table --route-table-id $RTB --subnet-id $SUBNET1
aws ec2 associate-route-table --route-table-id $RTB --subnet-id $SUBNET2

# 5. Create Security Group
echo -e "${YELLOW}Creating Security Group...${NC}"
SG=$(aws ec2 create-security-group \
    --group-name structcrew-sg \
    --description "Security group for StructCrew LeadGen" \
    --vpc-id $VPC_ID \
    --query 'GroupId' --output text)

aws ec2 authorize-security-group-ingress \
    --group-id $SG \
    --protocol tcp \
    --port 5000 \
    --cidr 0.0.0.0/0

aws ec2 authorize-security-group-ingress \
    --group-id $SG \
    --protocol tcp \
    --port 80 \
    --cidr 0.0.0.0/0

# 6. Create RDS Subnet Group
echo -e "${YELLOW}Creating RDS Subnet Group...${NC}"
aws rds create-db-subnet-group \
    --db-subnet-group-name structcrew-db-subnet \
    --db-subnet-group-description "Subnet group for StructCrew DB" \
    --subnet-ids '["'$SUBNET1'","'$SUBNET2'"]' || echo "Subnet group already exists"

# 7. Create RDS Instance
echo -e "${YELLOW}Creating RDS Instance...${NC}"
aws rds create-db-instance \
    --db-instance-identifier structcrew-db \
    --db-instance-class db.t3.micro \
    --engine postgres \
    --master-username postgres \
    --master-user-password $(openssl rand -base64 32) \
    --allocated-storage 20 \
    --db-subnet-group-name structcrew-db-subnet \
    --vpc-security-group-ids $SG \
    --publicly-accessible \
    --storage-encrypted || echo "RDS instance already exists"

# 8. Create Secrets Manager secrets
echo -e "${YELLOW}Creating Secrets...${NC}"

# Database password
DB_PASSWORD=$(openssl rand -base64 32)
aws secretsmanager create-secret \
    --name structcrew/db-password \
    --secret-string "$DB_PASSWORD" \
    --region $AWS_REGION || echo "Secret already exists"

# JWT Secret
JWT_SECRET=$(openssl rand -base64 32)
aws secretsmanager create-secret \
    --name structcrew/jwt-secret \
    --secret-string "$JWT_SECRET" \
    --region $AWS_REGION || echo "Secret already exists"

# 9. Create Application Load Balancer
echo -e "${YELLOW}Creating Application Load Balancer...${NC}"
ALB=$(aws elbv2 create-load-balancer \
    --name structcrew-alb \
    --subnets $SUBNET1 $SUBNET2 \
    --security-groups $SG \
    --scheme internet-facing \
    --type application \
    --query 'LoadBalancers[0].LoadBalancerArn' --output text)

# 10. Create Target Group
TG=$(aws elbv2 create-target-group \
    --name structcrew-tg \
    --protocol HTTP \
    --port 5000 \
    --vpc-id $VPC_ID \
    --target-type ip \
    --health-check-path /api/health \
    --query 'TargetGroups[0].TargetGroupArn' --output text)

# 11. Create Listener
aws elbv2 create-listener \
    --load-balancer-arn $ALB \
    --protocol HTTP \
    --port 80 \
    --default-actions Type=forward,TargetGroupArn=$TG

# 12. Create ECS Service
echo -e "${YELLOW}Creating ECS Service...${NC}"
aws ecs create-service \
    --cluster $CLUSTER_NAME \
    --service-name $SERVICE_NAME \
    --task-definition structcrew-leadgen \
    --desired-count 1 \
    --launch-type FARGATE \
    --network-configuration "awsvpcConfiguration={subnets=[$SUBNET1,$SUBNET2],securityGroups=[$SG],assignPublicIp=ENABLED}" \
    --load-balancers targetGroupArn=$TG,containerName=api,containerPort=5000 \
    --region $AWS_REGION || echo "Service already exists"

# 13. Create IAM Role for ECS Task Execution
echo -e "${YELLOW}Creating IAM Role...${NC}"
aws iam create-role \
    --role-name ecsTaskExecutionRole \
    --assume-role-policy-document '{
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "ecs-tasks.amazonaws.com"},
                "Action": "sts:AssumeRole"
            }
        ]
    }' || echo "Role already exists"

aws iam attach-role-policy \
    --role-name ecsTaskExecutionRole \
    --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy

# Output configuration
echo -e "${GREEN}=== Infrastructure Setup Complete ===${NC}"
echo -e "${GREEN}VPC ID: $VPC_ID${NC}"
echo -e "${GREEN}Subnets: $SUBNET1, $SUBNET2${NC}"
echo -e "${GREEN}Security Group: $SG${NC}"
echo -e "${GREEN}Load Balancer: $ALB${NC}"
echo -e "${GREEN}Target Group: $TG${NC}"
echo -e "${YELLOW}Update task-definition.json with these values before deploying${NC}"
