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

---

## Complete Command Reference (From Scratch on Windows)

### 1. Install AWS CLI & Connect IAM Account
```powershell
# Install AWS CLI on Windows
winget install Amazon.AWSCLI

# Reopen PowerShell and verify installation
aws --version

# Connect your IAM User (Access Key ID, Secret Access Key, region: us-east-1, output: json)
aws configure

# Verify AWS IAM identity
aws sts get-caller-identity
```

### 2. Initialize Git & Push to GitHub
```powershell
cd "c:\Users\hp\OneDrive\Desktop\Dev-Ops Project"

git init -b main
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

### 3. Launch Jenkins Controller EC2 on AWS
```powershell
python scripts/deploy.py --bootstrap-jenkins
```

### 4. Fix SSH Key Permissions on Windows & Unlock Jenkins
```powershell
# Restrict .pem file permissions so Windows OpenSSH accepts the key
icacls ".\bootstrap\keys\cloudops-jenkins.pem" /inheritance:r /grant:r "$($env:USERNAME):(R)"

# Retrieve the initial Jenkins admin password
ssh -i ".\bootstrap\keys\cloudops-jenkins.pem" ubuntu@<JENKINS_PUBLIC_IP> "sudo cat /var/lib/jenkins/secrets/initialAdminPassword"
```

*(If Jenkins stops responding on port `8080`, restart and verify it with:)*
```powershell
ssh -i ".\bootstrap\keys\cloudops-jenkins.pem" ubuntu@<JENKINS_PUBLIC_IP> "sudo systemctl restart jenkins; sleep 8; sudo systemctl status jenkins --no-pager -n 15; sudo ss -tlnp | grep 8080"
```

### 5. Live Failure & Recovery Demo Commands
```powershell
# Stop Apache on app-server-1 (Nginx routes to app-server-2; Nagios alerts CRITICAL)
ssh -i ".\bootstrap\keys\cloudops-jenkins.pem" ubuntu@<JENKINS_PUBLIC_IP> "cd /var/lib/jenkins/workspace/cloudops-pipeline/ansible && sudo ANSIBLE_CONFIG=./ansible.cfg ansible app-server-1 -i inventory.ini -b -m service -a 'name=apache2 state=stopped'"

# Restart Apache on app-server-1 (Load balancing & Nagios return to OK)
ssh -i ".\bootstrap\keys\cloudops-jenkins.pem" ubuntu@<JENKINS_PUBLIC_IP> "cd /var/lib/jenkins/workspace/cloudops-pipeline/ansible && sudo ANSIBLE_CONFIG=./ansible.cfg ansible app-server-1 -i inventory.ini -b -m service -a 'name=apache2 state=started'"
```

### 6. AWS CLI command in PowerShell to check the state of all your EC2 instances
```powershell
aws ec2 describe-instances --region us-east-1 --query "Reservations[].Instances[].{Name:Tags[?Key=='Name']|[0].Value,ID:InstanceId,State:State.Name,IP:PublicIpAddress}" --output table
```

### 7. Teardown (Destroy All AWS Resources)
1. In Jenkins (`http://<JENKINS_PUBLIC_IP>:8080`), run **Build with Parameters** -> `ACTION = destroy`.
2. In PowerShell, remove the Jenkins controller server as well:
```powershell
python scripts/destroy.py --all
```

### 8. Daily Laptop Startup & Stop Workflow (Every Time You Turn On Your Laptop)

#### A. First Check If Anything Is Already Running in AWS
```powershell
cd "c:\Users\hp\OneDrive\Desktop\Dev-Ops Project"
aws ec2 describe-instances --region us-east-1 --query "Reservations[].Instances[].{Name:Tags[?Key=='Name']|[0].Value,ID:InstanceId,State:State.Name,IP:PublicIpAddress}" --output table
```
- **If all 4 instances show `running`:** Closing your browser or shutting down your laptop does **not** stop AWS instances—just open their IPs directly in your browser:
  - Jenkins: `http://<cloudops-jenkins-controller-IP>:8080`
  - Web App: `http://<cloudops-monitor-web-proxy-IP>`
  - Nagios4: `http://<cloudops-monitor-nagios-server-IP>/nagios4` (`nagiosadmin` / `NagiosAdmin@123`)
- **Pause Mode between days (saves Jenkins plugins & `cloudops-pipeline` without billing compute):**
  1. In Jenkins, run **Build with Parameters** -> `ACTION = destroy` (deletes the 3 app/proxy/Nagios instances).
  2. **Stop** (do not terminate) the Jenkins EC2 instance:
     ```powershell
     aws ec2 stop-instances --region us-east-1 --instance-ids <JENKINS_INSTANCE_ID>
     ```
  3. Next time you turn on your laptop, start Jenkins again and check its new IP:
     ```powershell
     aws ec2 start-instances --region us-east-1 --instance-ids <JENKINS_INSTANCE_ID>
     aws ec2 describe-instances --region us-east-1 --query "Reservations[].Instances[].{Name:Tags[?Key=='Name']|[0].Value,ID:InstanceId,State:State.Name,IP:PublicIpAddress}" --output table
     ```
     Then open `http://<NEW_JENKINS_IP>:8080` and click **Build with Parameters** -> `ACTION = apply`.
- **If old/leftover instances are `running` or `stopped` and you want a fresh start:**
  1. Preferred clean stop (if Terraform state exists): run `ACTION = destroy` in Jenkins, then `python scripts/destroy.py --all` in PowerShell.
  2. Force-terminate leftover instances via AWS CLI and wait until terminated (replace IDs from the table above):
     ```powershell
     aws ec2 terminate-instances --region us-east-1 --instance-ids <ID1> <ID2> <ID3> <ID4>
     aws ec2 wait instance-terminated --region us-east-1 --instance-ids <ID1> <ID2> <ID3> <ID4>
     ```
  3. Clean any leftover key pairs / IAM role if Terraform state was lost:
     ```powershell
     aws ec2 delete-key-pair --region us-east-1 --key-name cloudops-jenkins-key
     aws ec2 delete-key-pair --region us-east-1 --key-name cloudops-monitor-key
     aws iam remove-role-from-instance-profile --instance-profile-name cloudops-jenkins-profile --role-name cloudops-jenkins-ec2-role
     aws iam delete-instance-profile --instance-profile-name cloudops-jenkins-profile
     aws iam detach-role-policy --role-name cloudops-jenkins-ec2-role --policy-arn arn:aws:iam::aws:policy/AmazonEC2FullAccess
     aws iam delete-role --role-name cloudops-jenkins-ec2-role
     ```

#### B. Start Everything Fresh From Scratch
```powershell
cd "c:\Users\hp\OneDrive\Desktop\Dev-Ops Project"
python scripts/deploy.py --bootstrap-jenkins
```
1. Unlock the `.pem` key on Windows & grab the initial Jenkins password:
   ```powershell
   icacls ".\bootstrap\keys\cloudops-jenkins.pem" /inheritance:r /grant:r "$($env:USERNAME):(R)"
   ssh -i ".\bootstrap\keys\cloudops-jenkins.pem" ubuntu@<JENKINS_PUBLIC_IP> "sudo cat /var/lib/jenkins/secrets/initialAdminPassword"
   ```
2. Open `http://<JENKINS_PUBLIC_IP>:8080`, install suggested plugins, create `cloudops-pipeline` (`Pipeline script from SCM` -> `Git` -> your repo URL -> branch `*/main` -> `Jenkinsfile`), and click **Build Now**.
3. Wait ~5–7 minutes for Jenkins to print your live **Web Application URL** and **Nagios4 Dashboard URL**.

### 9. Troubleshooting & AWS Quota Notes
```powershell
# Check all EC2 instances, states, and public IPs in us-east-1
aws ec2 describe-instances --region us-east-1 --query "Reservations[].Instances[].{Name:Tags[?Key=='Name']|[0].Value,ID:InstanceId,State:State.Name,IP:PublicIpAddress}" --output table

# Unlock and remove read-only .pem key before re-running bootstrap Terraform
icacls ".\bootstrap\keys\cloudops-jenkins.pem" /inheritance:e /grant:r "$($env:USERNAME):F"
attrib -R ".\bootstrap\keys\cloudops-jenkins.pem"
Remove-Item -Force ".\bootstrap\keys\cloudops-jenkins.pem" -ErrorAction SilentlyContinue

# Clean up a partial or standalone Jenkins bootstrap
terraform -chdir=bootstrap destroy -auto-approve
```

- **AWS `VcpuLimitExceeded` & Free Tier Eligibility:** Newer AWS Free Plan accounts enforce an **8-vCPU quota** and allow Free-Tier-eligible 2-vCPU types like `t3.micro` and `t3.small` (not `t2.micro`). By default this project launches **4 EC2 instances total (`8 vCPUs`)**: `jenkins-controller` (`t3.small`, 2 vCPUs), `nagios-server` (`t3.micro`, 2 vCPUs), `web-proxy` (`t3.micro`, 2 vCPUs), and `app-server-1` (`t3.micro`, 2 vCPUs).
- **`Access is denied` on `cloudops-jenkins.pem`:** Setting the `.pem` file to Read-Only with `icacls` blocks Terraform from overwriting it on a re-run; `scripts/deploy.py` now clears this automatically, or you can remove the old `.pem` manually with the commands above.



