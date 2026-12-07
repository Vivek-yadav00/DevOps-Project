#!/usr/bin/env python3
"""
Destroys AWS resources created by Terraform to prevent ongoing charges.

Usage:
  python scripts/destroy.py              # Destroy 3-tier app + Nagios resources (terraform/)
  python scripts/destroy.py --all        # Destroy app + Nagios AND the Jenkins server (bootstrap/)
"""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
TERRAFORM_DIR = ROOT_DIR / "terraform"
BOOTSTRAP_DIR = ROOT_DIR / "bootstrap"


def destroy_dir(tf_dir: Path, label: str) -> None:
    if not (tf_dir / "terraform.tfstate").exists():
        print(f">>> No terraform.tfstate found in {label}, skipping.")
        return
    print(f">>> Destroying {label} AWS resources via Terraform...")
    result = subprocess.run(["terraform", "destroy", "-auto-approve"], cwd=tf_dir)
    if result.returncode != 0:
        sys.exit(result.returncode)


def main() -> None:
    parser = argparse.ArgumentParser(description="Destroy CloudOps AWS Infrastructure")
    parser.add_argument(
        "--all",
        action="store_true",
        help="Also destroy the Jenkins controller EC2 in bootstrap/",
    )
    args = parser.parse_args()

    destroy_dir(TERRAFORM_DIR, "3-tier app & Nagios (terraform/)")
    if args.all:
        destroy_dir(BOOTSTRAP_DIR, "Jenkins controller (bootstrap/)")

    print(">>> Teardown complete.")


if __name__ == "__main__":
    main()
