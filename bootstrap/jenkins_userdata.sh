#!/bin/bash
set -euxo pipefail

# 1. Add 2GB swap so Jenkins + JVM runs smoothly on t3.micro Free Tier
if [ ! -f /swapfile ]; then
  fallocate -l 2G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

export DEBIAN_FRONTEND=noninteractive
rm -f /etc/apt/sources.list.d/jenkins.list
apt-get update -y
apt-get install -y curl wget gnupg2 software-properties-common lsb-release ca-certificates git unzip python3 python3-pip fontconfig openjdk-21-jre
update-alternatives --set java /usr/lib/jvm/java-21-openjdk-amd64/bin/java || true

# 2. Install Jenkins
mkdir -p /etc/apt/keyrings /usr/share/keyrings
wget -O /usr/share/keyrings/jenkins-keyring.asc https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key
echo "deb [signed-by=/usr/share/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/" > /etc/apt/sources.list.d/jenkins.list
apt-get update -y
apt-get install -y jenkins
systemctl enable jenkins
systemctl start jenkins

# 3. Install Terraform
wget -O- https://apt.releases.hashicorp.com/gpg | gpg --yes --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" > /etc/apt/sources.list.d/hashicorp.list
apt-get update -y
apt-get install -y terraform

# 4. Install Ansible
add-apt-repository --yes --update ppa:ansible/ansible
apt-get install -y ansible

# 5. Install AWS CLI v2
curl -fsSL "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "/tmp/awscliv2.zip"
unzip -qo /tmp/awscliv2.zip -d /tmp
/tmp/aws/install --update
rm -rf /tmp/aws /tmp/awscliv2.zip

# Allow jenkins user to read SSH keys cleanly
mkdir -p /var/lib/jenkins/.ssh
chown -R jenkins:jenkins /var/lib/jenkins/.ssh
chmod 700 /var/lib/jenkins/.ssh
