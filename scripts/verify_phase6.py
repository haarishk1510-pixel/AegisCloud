"""Confirm intended permissions, application traffic and audit reporting."""
from pathlib import Path
import subprocess

import httpx

local = Path(__file__).resolve().parents[1] / ".local"


def check(identity, expected, *args):
    cmd = ["kubectl", "--kubeconfig", str(local/("aegis-"+identity)),
           "-n", "aegis-lab", "auth", "can-i", *args]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    if result.stdout.strip() != expected:
        raise RuntimeError(f"Unexpected authorization result for {identity} {args}")


for identity in ("inventory", "recovery", "telemetry"):
    check(identity, "no", "list", "secrets")
    check(identity, "no", "create", "pods", "--subresource=exec")
    check(identity, "no", "patch", "deployments/other")
    check(identity, "yes" if identity == "recovery" else "no", "patch", "deployments/demo")
check("inventory", "yes", "list", "pods")
print("13 expected RBAC decisions confirmed")


def auth(role):
    return {"Authorization": "Bearer " + (local/(role+".token")).read_text().strip()}


with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False, timeout=15) as api:
    assert api.get("/api/inventory", headers=auth("viewer")).raise_for_status().json()["nodes"]
    assert api.get("/api/security/report", headers=auth("viewer")).status_code == 403
    report = api.get("/api/security/report", headers=auth("admin")).raise_for_status().json()
    assert any(row["kind"] == "access_denied" for row in report["recent"])
    print(report["counts"])
    data = api.get("/api/anomalies/latest", headers=auth("viewer")).raise_for_status().json()
    print(data)
    assert data["state"] == "scored", "Wait for 17 real samples"
