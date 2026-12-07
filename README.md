# Automated Cloud Infrastructure & Monitoring System

An end-to-end 3-tier DevOps automation project built with **Terraform**, **Ansible**, **Jenkins**, **AWS EC2**, and **Nagios** (with **Nginx** + **Apache**).

## Architecture

```
[Developer / Git Push]
          │
          ▼
[Jenkins Controller EC2]  (bootstrap/ -> runs Jenkinsfile CI/CD pipeline)
   ├── Stage 1-3: Terraform  ──► Provisions AWS VPC, SGs & 4 EC2 Instances
   └── Stage 4-6: Ansible    ──► Configures Nginx, Apache, Web App & Nagios4
          │
          ▼
Internet ──► [web-proxy] (EC2 - Nginx Reverse Proxy / Load Balancer)
                ├────────────────────┐
                ▼                    ▼
         [app-server-1]       [app-server-2]   (EC2 - Apache2 + Web App + NRPE)
                ▲                    ▲
                └─────────┬──────────┘
                          │ (NRPE 5666 / HTTP 80)
                   [nagios-server]             (EC2 - Nagios4 Core Dashboard)
```

### Technology Roles

| Technology | Role in This Project |
|---|---|
| **AWS EC2 & VPC** | Hosts Jenkins Controller, Nginx Reverse Proxy, 2x Apache App Servers, and Nagios4 Monitoring Server. |
| **Terraform** | Provisions all AWS networking, Security Groups, SSH keys, EC2 instances, and auto-generates `ansible/inventory.ini`. |
| **Jenkins** | Runs the CI/CD pipeline (`Jenkinsfile`) to validate, provision (or destroy), configure, and verify the 3-tier stack. |
| **Ansible** | Configures Nginx load balancer, Apache2 backends, deploys the web app, and sets up Nagios4 + NRPE monitoring. |
| **Nagios4** | Continuously monitors Ping/SSH, CPU Load, Memory, Disk (`/`), Nginx `/nginx-health`, and Apache `/health.json`. |
| **Python** | Helper scripts for Jenkins bootstrapping, SSH readiness checks, load-balancer/Nagios verification, and teardown. |

---

## Prerequisites (Your Windows Machine)

1. **Terraform** (already installed: `terraform version`)
2. **Python 3.10+** (already installed)
3. **Git** (already installed — push this repo to GitHub so Jenkins can pull it)
4. **AWS CLI & Credentials**:
   - Install AWS CLI: `winget install Amazon.AWSCLI`
   - Configure credentials: `aws configure` (Access Key ID, Secret Access Key, region `us-east-1`)

> No Docker or local Windows Ansible setup is required! Jenkins runs on an Ubuntu EC2 instance with Terraform and Ansible pre-installed.

---

## Step-by-Step Deployment

### Step 1: Push Project to GitHub
Initialize Git in this folder and push to a GitHub repository so Jenkins can check out the `Jenkinsfile` and playbooks.

### Step 2: Bootstrap the Jenkins Controller on AWS
Run from PowerShell in the project root:
```powershell
python scripts/deploy.py --bootstrap-jenkins
```
This provisions the Jenkins EC2 instance (`t3.micro` with 2 GB swap, IAM EC2 role, Jenkins, Terraform, and Ansible pre-installed) and prints:
- The **Jenkins Web UI URL** (`http://<jenkins-ip>:8080`)
- The SSH command to read `/var/lib/jenkins/secrets/initialAdminPassword`

### Step 3: Run the Jenkins Pipeline
1. Open the Jenkins URL, unlock Jenkins, install suggested plugins, and create an admin user.
2. Click **New Item** -> **Pipeline** -> **Pipeline script from SCM** -> **Git**, enter your GitHub repository URL, and set Script Path to `Jenkinsfile`.
3. Click **Build with Parameters** -> `ACTION = apply` -> **Build**.
4. Jenkins automatically runs Terraform + Ansible + Health Verification and prints:
   - **Web Application URL:** `http://<web-proxy-public-ip>`
   - **Nagios4 Dashboard URL:** `http://<nagios-server-public-ip>/nagios4` (`nagiosadmin` / `NagiosAdmin@123`)

---

## Live Demo Scenarios

1. **Load Balancing Check:** Refresh `http://<web-proxy-public-ip>` (or run `python scripts/health_check.py`) to watch Nginx distribute traffic between `app-server-1` and `app-server-2`.
2. **Nagios Failure Detection & Alerting:** SSH into `app-server-1` and stop Apache (`sudo systemctl stop apache2`). Within 1–2 minutes, Nagios4 turns **CRITICAL (Red)** for `Apache Backend HTTP` on `app-server-1`, while Nginx keeps serving the website through `app-server-2`.

---

## Teardown (Avoid AWS Charges)

1. In Jenkins, run **Build with Parameters** with `ACTION = destroy` (or run `python scripts/destroy.py`) to destroy the 3-tier app and Nagios server.
2. When completely done with the project, destroy the Jenkins controller too:
   ```powershell
   python scripts/destroy.py --all
   ```
