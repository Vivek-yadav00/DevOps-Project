output "jenkins_public_ip" {
  description = "Public IP of the Jenkins Controller EC2"
  value       = aws_instance.jenkins_server.public_ip
}

output "jenkins_url" {
  description = "Jenkins Web UI URL"
  value       = "http://${aws_instance.jenkins_server.public_ip}:8080"
}

output "jenkins_ssh_key_path" {
  description = "Path to Jenkins SSH private key"
  value       = local_sensitive_file.jenkins_pem.filename
}

output "get_initial_admin_password_cmd" {
  description = "Run this command ~2-3 minutes after apply to retrieve the initial Jenkins admin password"
  value       = "ssh -i ${local_sensitive_file.jenkins_pem.filename} ubuntu@${aws_instance.jenkins_server.public_ip} sudo cat /var/lib/jenkins/secrets/initialAdminPassword"
}
