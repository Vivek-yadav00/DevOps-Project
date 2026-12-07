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
  description = "EC2 instance type for Jenkins server (t3.small is Free-Tier eligible with 2GB RAM and 2 vCPUs)"
  type        = string
  default     = "t3.small"
}

variable "allowed_cidr" {
  description = "CIDR block allowed to access Jenkins UI (8080) and SSH (22). Restrict to YOUR_IP/32 in production."
  type        = string
  default     = "0.0.0.0/0"
}
