"""Live check. Adds a snapshot. Pass --restart-db to test persistence."""
import argparse
import json
from pathlib import Path
import subprocess
import time

import httpx

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--restart-db", action="store_true")
args = parser.parse_args()
local = Path(__file__).resolve().parents[1] / ".local"


def auth(role):
    return {"Authorization": "Bearer " + (local / f"{role}.token").read_text().strip()}


with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False, timeout=20) as api:
    assert api.get("/health").status_code == 200
    assert api.get("/api/inventory").status_code == 401
    viewer = auth("viewer")
    assert api.post("/api/snapshots", headers=viewer).status_code == 403
    response = api.get("/api/inventory", headers=viewer).raise_for_status()
    live = response.json()
    for resource in ("pods", "nodes", "deployments", "services"):
        raw = subprocess.check_output([
            "kubectl", "--kubeconfig", str(local / "kubeconfig"), "--context", "kind-aegis",
            "-n", "aegis-lab", "get", resource, "-o", "json"], timeout=15)
        names = {obj["metadata"]["name"] for obj in json.loads(raw)["items"]}
        assert names and names == {obj["name"] for obj in live[resource]}, resource
    print(live)
    snapshot = api.post("/api/snapshots", headers=auth("admin")).raise_for_status().json()
    if args.restart_db:
        subprocess.run(["docker", "--context", "colima-aegis", "restart", "aegis-postgres"],
                       check=True, timeout=60)
    for attempt in range(30):
        result = api.get("/api/snapshots", headers=viewer)
        if result.status_code != 503:
            break
        time.sleep(1)
    assert snapshot in result.raise_for_status().json()
    print("Verified snapshot", snapshot["id"], snapshot["captured_at"])
