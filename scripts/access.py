"""Provision role bindings and refresh short-lived local runtime identities."""
import json
import os
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
local = root / ".local"
ns = "aegis-lab"
context = "kind-aegis"
os.umask(0o077)


def admin(*args, data=None):
    return subprocess.run(["kubectl", "--kubeconfig", str(local/"kubeconfig"),
                           "--context", context, *args], input=data, text=True,
                          stdout=subprocess.PIPE, check=True).stdout.strip()


def apply(kind, name, namespace, **fields):
    version = "v1" if kind == "ServiceAccount" else "rbac.authorization.k8s.io/v1"
    metadata = dict(name=name)
    if namespace:
        metadata["namespace"] = namespace
    print(admin("apply", "-f", "-", data=json.dumps(dict(
        apiVersion=version, kind=kind, metadata=metadata, **fields))))


def rule(resource, verbs, group="", name=None):
    result = dict(apiGroups=[group], resources=resource.split(), verbs=verbs.split())
    if name:
        result["resourceNames"] = [name]
    return result


def grant(account, namespace, *rules):
    kind = "Role" if namespace else "ClusterRole"
    apply(kind, account, namespace, rules=rules)
    apply(kind+"Binding", account, namespace,
          subjects=[dict(kind="ServiceAccount", name=account, namespace=ns)],
          roleRef=dict(apiGroup="rbac.authorization.k8s.io", kind=kind, name=account))


if admin("get", "nodes", "-o", "name") != "node/aegis-control-plane":
    raise SystemExit("Expected dedicated Aegis node")
cluster = json.loads(admin("config", "view", "--minify", "--raw", "-o",
                           "jsonpath={.clusters[0].cluster}"))
if not cluster["server"].startswith("https://127.0.0.1:"):
    raise SystemExit("Expected local cluster")
local.chmod(0o700)
print(admin("apply", "-f", str(root/"infra/isolation.yaml")))
if not admin("get", "namespace", "aegis-monitoring", "--ignore-not-found", "-o", "name"):
    print(admin("create", "namespace", "aegis-monitoring"))
accounts = ["aegis-inventory", "aegis-recovery", "aegis-telemetry"]
for name in accounts:
    apply("ServiceAccount", name, ns, automountServiceAccountToken=False)
grant(accounts[0], None, rule("nodes", "list"))
grant(accounts[0], ns, rule("pods services", "list"), rule("deployments", "list", "apps"))
demo = rule("services/proxy", "get", name="demo:80")
grant(accounts[1], ns, rule("deployments", "get patch", "apps", "demo"), demo)
grant(accounts[2], ns, demo)
grant(accounts[2], "aegis-monitoring", rule("services/proxy", "get", name="prometheus:9090"))
for name in accounts:
    token = admin("-n", ns, "create", "token", name, "--duration=8h")
    config = dict(apiVersion="v1", kind="Config",
                  clusters=[dict(name=context, cluster=cluster)],
                  users=[dict(name=name, user=dict(token=token))],
                  contexts=[dict(name=context, context=dict(cluster=context, user=name, namespace=ns))])
    config["current-context"] = context
    temp = local/(name+".tmp")
    temp.write_text(json.dumps(config))
    temp.chmod(0o600)
    temp.replace(local/name)
