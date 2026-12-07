variable "aws_region" {
  description = "AWS region to deploy the infrastructure"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project prefix for tagging AWS resources"
  type        = string
  default     = "cloudops-monitor"
}

variable "environment" {
  description = "Deployment environment name"
  type        = string
  default     = "dev"
}

variable "vpc_cidr" {
  description = "CIDR block for the VPC"
  type        = string
  default     = "10.20.0.0/16"
}

variable "public_subnet_cidr" {
  description = "CIDR block for the public subnet"
  type        = string
  default     = "10.20.1.0/24"
}

variable "instance_type" {
  description = "EC2 instance type for all nodes (Free Tier eligible: t3.micro = 2 vCPUs)"
  type        = string
  default     = "t3.micro"
}

variable "app_instance_count" {
  description = "Number of backend Apache application servers (1 keeps total stack at 4 instances / 8 vCPUs with Jenkins)"
  type        = number
  default     = 1
}

variable "allowed_ssh_cidr" {
  description = "CIDR allowed to access SSH and Nagios dashboard (restrict to YOUR_IP/32 for security)"
  type        = string
  default     = "0.0.0.0/0"
}
