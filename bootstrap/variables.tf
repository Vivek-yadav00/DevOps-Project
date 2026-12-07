variable "aws_region" {
  description = "AWS region for the Jenkins control server"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project prefix"
  type        = string
  default     = "cloudops"
}

variable "jenkins_instance_type" {
  description = "EC2 instance type for Jenkins server (t3.micro works with 2GB swap configured by user_data; t3.small recommended)"
  type        = string
  default     = "t3.micro"
}

variable "allowed_cidr" {
  description = "CIDR block allowed to access Jenkins UI (8080) and SSH (22). Restrict to YOUR_IP/32 in production."
  type        = string
  default     = "0.0.0.0/0"
}
