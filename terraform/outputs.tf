output "nagios_server_public_ip" {
  description = "Public IP of the Nagios monitoring server"
  value       = aws_instance.nagios_server.public_ip
}

output "web_proxy_public_ip" {
  description = "Public IP of the Nginx Reverse Proxy / Load Balancer"
  value       = aws_instance.web_proxy.public_ip
}

output "app_server_public_ips" {
  description = "Public IPs of backend Apache app servers"
  value       = aws_instance.app_server[*].public_ip
}

output "app_server_private_ips" {
  description = "Private IPs of backend Apache app servers"
  value       = aws_instance.app_server[*].private_ip
}

output "application_url" {
  description = "Live Web Application URL (via Nginx Load Balancer)"
  value       = "http://${aws_instance.web_proxy.public_ip}"
}

output "nagios_dashboard_url" {
  description = "Nagios Monitoring Dashboard URL"
  value       = "http://${aws_instance.nagios_server.public_ip}/nagios4"
}

output "ssh_private_key_path" {
  description = "Path to the auto-generated SSH private key"
  value       = local_sensitive_file.private_key.filename
}
