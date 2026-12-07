#!/usr/bin/env python3
"""
AWS Infrastructure & Monitoring Deployment Helper (Terraform + Ansible + Jenkins + Nagios).

Usage:
  python scripts/deploy.py --bootstrap-jenkins   # Step 1 (from Windows): Provision Jenkins Controller EC2 on AWS
  python scripts/deploy.py --wait-ssh-only       # Used by Jenkinsfile: wait for EC2 SSH readiness
  python scripts/deploy.py                       # Full local CLI deploy (Linux/WSL with native Ansible)
"""

import argparse
import json
import os
import shutil
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BOOTSTRAP_DIR = ROOT_DIR / "bootstrap"
TERRAFORM_DIR = ROOT_DIR / "terraform"
ANSIBLE_DIR = ROOT_DIR / "ansible"


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    print(f"\n>>> Running: {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=True)


def check_aws_credentials() -> None:
    has_env = bool(os.environ.get("AWS_ACCESS_KEY_ID") and os.environ.get("AWS_SECRET_ACCESS_KEY"))
    aws_creds_file = Path.home() / ".aws" / "credentials"
    # On EC2 with an IAM Instance Profile, metadata service provides credentials
    if not has_env and not aws_creds_file.exists() and not os.environ.get("JENKINS_HOME"):
        print(
            "\n[ERROR] AWS credentials not found!\n"
            "Please configure AWS credentials using one of these methods:\n"
            "  1. Install AWS CLI and run: aws configure\n"
            "  2. Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY environment variables\n",
            file=sys.stderr,
        )
        sys.exit(1)


def wait_for_port(hosts: list[str], port: int, label: str, timeout_sec: int = 360) -> None:
    print(f"\n>>> Waiting for {label} (port {port}) on {len(hosts)} host(s)...")
    pending = set(hosts)
    deadline = time.time() + timeout_sec

    while pending and time.time() < deadline:
        for ip in list(pending):
            try:
                with socket.create_connection((ip, port), timeout=3):
                    print(f"    [OK] {label} reachable at {ip}:{port}")
                    pending.remove(ip)
            except OSError:
                pass
        if pending:
            time.sleep(5)

    if pending:
        raise TimeoutError(f"Timed out waiting for {label} on: {', '.join(sorted(pending))}")


def get_terraform_outputs(tf_dir: Path) -> dict:
    raw = subprocess.check_output(["terraform", "output", "-json"], cwd=tf_dir, text=True)
    return json.loads(raw)


def bootstrap_jenkins() -> None:
    if not shutil.which("terraform"):
        print("[ERROR] Terraform not found in PATH.", file=sys.stderr)
        sys.exit(1)

    check_aws_credentials()
    # Clear Windows read-only ACL/attribute if a previous .pem key exists so Terraform can write it
    for pem in (BOOTSTRAP_DIR / "keys").glob("*.pem"):
        if os.name == "nt" and os.environ.get("USERNAME"):
            subprocess.run(
                ["icacls", str(pem), "/grant:r", f"{os.environ['USERNAME']}:F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        os.chmod(pem, stat.S_IWRITE | stat.S_IREAD)
    run(["terraform", "init"], cwd=BOOTSTRAP_DIR)
    run(["terraform", "apply", "-auto-approve"], cwd=BOOTSTRAP_DIR)

    outputs = get_terraform_outputs(BOOTSTRAP_DIR)
    jenkins_ip = outputs["jenkins_public_ip"]["value"]
    jenkins_url = outputs["jenkins_url"]["value"]
    admin_cmd = outputs["get_initial_admin_password_cmd"]["value"]

    wait_for_port([jenkins_ip], 22, "SSH")
    print("\n>>> Jenkins is installing via EC2 user_data (usually takes ~2-3 minutes)...")
    wait_for_port([jenkins_ip], 8080, "Jenkins Web UI", timeout_sec=420)

    print("\n" + "=" * 70)
    print("JENKINS CONTROLLER READY!")
    print("=" * 70)
    print(f"Jenkins URL             : {jenkins_url}")
    print(f"Get Initial Password    : {admin_cmd}")
    print("\nNext Steps:")
    print("  1. Open the Jenkins URL above and paste the initial admin password.")
    print("  2. Install suggested plugins and create your admin user.")
    print("  3. Create a Pipeline job pointing to this Git repo's Jenkinsfile.")
    print("  4. Click 'Build with Parameters' -> ACTION=apply!")
    print("=" * 70)


def wait_ssh_only() -> None:
    outputs = get_terraform_outputs(TERRAFORM_DIR)
    nagios_ip = outputs["nagios_server_public_ip"]["value"]
    proxy_ip = outputs["web_proxy_public_ip"]["value"]
    app_ips = outputs["app_server_public_ips"]["value"]

    wait_for_port([nagios_ip, proxy_ip, *app_ips], 22, "SSH")
    time.sleep(10)


def full_cli_deploy() -> None:
    if not shutil.which("terraform"):
        print("[ERROR] Terraform not found in PATH.", file=sys.stderr)
        sys.exit(1)

    check_aws_credentials()
    run(["terraform", "init"], cwd=TERRAFORM_DIR)
    run(["terraform", "apply", "-auto-approve"], cwd=TERRAFORM_DIR)

    wait_ssh_only()

    if shutil.which("ansible-playbook"):
        for key in (TERRAFORM_DIR / "keys").glob("*.pem"):
            os.chmod(key, 0o400)
        run(["ansible-playbook", "-i", "inventory.ini", "site.yml"], cwd=ANSIBLE_DIR)
    elif shutil.which("wsl"):
        wsl_root = subprocess.check_output(["wsl", "wslpath", "-a", str(ROOT_DIR)], text=True).strip()
        cmd = (
            f"cd '{wsl_root}/ansible' && "
            f"chmod 400 ../terraform/keys/*.pem && "
            f"ANSIBLE_CONFIG=./ansible.cfg ansible-playbook -i inventory.ini site.yml"
        )
        run(["wsl", "bash", "-lc", cmd])
    else:
        print(
            "\n[INFO] Ansible does not run natively on Windows.\n"
            "Use the Jenkins CI/CD pipeline instead:\n"
            "  python scripts/deploy.py --bootstrap-jenkins\n",
            file=sys.stderr,
        )
        sys.exit(1)

    outputs = get_terraform_outputs(TERRAFORM_DIR)
    print("\n" + "=" * 65)
    print("DEPLOYMENT COMPLETE!")
    print("=" * 65)
    print(f"Web Application (Nginx LB) : {outputs['application_url']['value']}")
    print(f"Nagios4 Dashboard          : {outputs['nagios_dashboard_url']['value']}")
    print("Nagios Login               : nagiosadmin / NagiosAdmin@123")
    print("=" * 65)


def main() -> None:
    parser = argparse.ArgumentParser(description="CloudOps Deployment Orchestrator")
    parser.add_argument(
        "--bootstrap-jenkins",
        action="store_true",
        help="Provision the Jenkins Controller EC2 instance on AWS",
    )
    parser.add_argument(
        "--wait-ssh-only",
        action="store_true",
        help="Wait until Terraform-provisioned EC2 instances accept SSH",
    )
    args = parser.parse_args()

    if args.bootstrap_jenkins:
        bootstrap_jenkins()
    elif args.wait_ssh_only:
        wait_ssh_only()
    else:
        full_cli_deploy()


if __name__ == "__main__":
    main()
