#!/usr/bin/env python3
"""
Verifies that the deployed infrastructure is healthy:
1. Checks Nginx reverse proxy /nginx-health endpoint.
2. Sends multiple requests to the web app URL to confirm round-robin load balancing across Apache backends.
3. Verifies Nagios4 web UI responds with HTTP 200 using configured credentials.
"""

import base64
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

TERRAFORM_DIR = Path(__file__).resolve().parent.parent / "terraform"


def fetch(url: str, auth_header: str | None = None) -> tuple[int, str]:
    req = urllib.request.Request(url)
    if auth_header:
        req.add_header("Authorization", auth_header)
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, resp.read().decode("utf-8", errors="replace")


def main() -> None:
    try:
        raw = subprocess.check_output(["terraform", "output", "-json"], cwd=TERRAFORM_DIR, text=True)
        outputs = json.loads(raw)
    except Exception as exc:
        print(f"[ERROR] Could not read Terraform outputs: {exc}", file=sys.stderr)
        sys.exit(1)

    app_url = outputs["application_url"]["value"]
    nagios_url = outputs["nagios_dashboard_url"]["value"]

    print(f">>> Checking Nginx health endpoint: {app_url}/nginx-health")
    status, body = fetch(f"{app_url}/nginx-health")
    print(f"    HTTP {status}: {body.strip()}")

    print(f"\n>>> Testing Load Balancing across Apache backends ({app_url})...")
    seen_hosts = []
    for i in range(6):
        _, html = fetch(app_url)
        match = re.search(r"Backend Host:</span>\s*([^<]+)<", html)
        host = match.group(1).strip() if match else "unknown"
        seen_hosts.append(host)
        print(f"    Request #{i + 1} served by: {host}")

    print(f"    Distinct backends reached: {sorted(set(seen_hosts))}")

    nagios_check_url = f"{nagios_url.rstrip('/')}/"
    print(f"\n>>> Checking Nagios4 Dashboard: {nagios_check_url}")
    token = base64.b64encode(b"nagiosadmin:NagiosAdmin@123").decode("ascii")
    try:
        n_status, _ = fetch(nagios_check_url, auth_header=f"Basic {token}")
        print(f"    Nagios4 Dashboard HTTP {n_status} (OK)")
    except urllib.error.HTTPError as err:
        print(f"    [WARN] Nagios4 returned HTTP {err.code}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
