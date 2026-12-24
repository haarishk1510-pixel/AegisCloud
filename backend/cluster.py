import json
import subprocess

from .storage import LOCAL


def inventory():
    result = subprocess.run([
        "kubectl", "--kubeconfig", str(LOCAL / "aegis-inventory"),
        "--context", "kind-aegis", "--namespace", "aegis-lab",
        "--request-timeout=5s", "get", "nodes,pods,deployments,services", "-o", "json"
    ], capture_output=True, check=True, timeout=12)
    data = {"cluster": "aegis", "namespace": "aegis-lab", "nodes": [],
            "pods": [], "deployments": [], "services": []}
    # Only return operational fields. Raw manifests can contain sensitive data.
    for item in json.loads(result.stdout)["items"]:
        name = item["metadata"]["name"]
        status = item.get("status", {})
        spec = item.get("spec", {})
        conditions = {c["type"]: c["status"] for c in status.get("conditions", [])}
        match item["kind"]:
            case "Node":
                data["nodes"].append(dict(name=name, ready=conditions.get("Ready", "Unknown")))
            case "Pod":
                states = status.get("containerStatuses", [])
                data["pods"].append(dict(
                    name=name, app=item["metadata"].get("labels", {}).get("app"), node=spec.get("nodeName"), phase=status.get("phase"),
                    ready=conditions.get("Ready", "Unknown"),
                    containers=len(spec["containers"]),
                    running=sum("running" in c["state"] for c in states),
                    restarts=sum(c["restartCount"] for c in states)))
            case "Deployment":
                data["deployments"].append(dict(
                    name=name, revision=item["metadata"].get("annotations", {}).get("deployment.kubernetes.io/revision"), desired=spec.get("replicas", 1),
                    available=status.get("availableReplicas", 0),
                    updated=status.get("updatedReplicas", 0)))
            case "Service":
                data["services"].append(dict(name=name, app=spec.get("selector", {}).get("app"), address=spec.get("clusterIP"),
                                             ports=[p["port"] for p in spec.get("ports", [])]))
    return data
