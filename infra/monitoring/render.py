"""Render a Kubernetes List using the local Kind node's current address and public CA."""
import hashlib
import json
import subprocess
from pathlib import Path

from dashboard import dashboard

root = Path(__file__).resolve().parent
ns = "aegis-monitoring"
items = []


def add(kind, name, version="v1", namespace=ns, **fields):
    meta = dict(name=name)
    if namespace:
        meta["namespace"] = namespace
    items.append(dict(apiVersion=version, kind=kind, metadata=meta, **fields))


add("Namespace", ns, namespace=None)
rbac = "rbac.authorization.k8s.io/v1"
for account, scope, resources, verbs in [
    ("prometheus", None, ["nodes/metrics"], ["get"]),
    ("alloy", "aegis-lab", ["pods", "pods/log"], ["get", "list", "watch"]),
]:
    add("ServiceAccount", account)
    kind = "Role" if scope else "ClusterRole"
    name = "aegis-" + account
    add(kind, name, rbac, scope, rules=[dict(apiGroups=[""], resources=resources, verbs=verbs)])
    add(kind+"Binding", name, rbac, scope,
        roleRef=dict(apiGroup="rbac.authorization.k8s.io", kind=kind, name=name),
        subjects=[dict(kind="ServiceAccount", name=account, namespace=ns)])

ip = subprocess.check_output(["kubectl", "--context", "kind-aegis", "get", "node",
    "aegis-control-plane", "-o", 'jsonpath={.status.addresses[?(@.type=="InternalIP")].address}'], text=True)
cert = subprocess.check_output(["docker", "--context", "colima-aegis", "exec",
    "aegis-control-plane", "cat", "/var/lib/kubelet/pki/kubelet.crt"], text=True)


def service(name, image, port, uid, memory, data, args, env=None, mounts=None):
    labels = {"app": name}
    add("ConfigMap", name, data=data)
    add("PersistentVolumeClaim", name, spec=dict(accessModes=["ReadWriteOnce"],
        resources=dict(requests=dict(storage="1Gi")), storageClassName="standard"))
    add("Service", name, spec=dict(selector=labels, ports=[dict(port=port)]))
    container = dict(name=name, image=image, args=args, env=env or [],
        ports=[dict(containerPort=port)],
        readinessProbe=dict(tcpSocket=dict(port=port), periodSeconds=5),
        resources=dict(requests=dict(cpu="30m", memory="64Mi"),
                       limits=dict(cpu="600m", memory=f"{memory}Mi")),
        securityContext=dict(allowPrivilegeEscalation=False, capabilities=dict(drop=["ALL"])),
        volumeMounts=[dict(name="data", mountPath="/data"),
                      dict(name="config", mountPath="/config", readOnly=True)] + (mounts or []))
    spec = dict(containers=[container], securityContext=dict(runAsNonRoot=True,
        runAsUser=uid, fsGroup=uid, seccompProfile=dict(type="RuntimeDefault")),
        automountServiceAccountToken=name in ("prometheus", "alloy"),
        volumes=[dict(name="config", configMap=dict(name=name)),
                 dict(name="data", persistentVolumeClaim=dict(claimName=name))])
    if spec["automountServiceAccountToken"]:
        spec["serviceAccountName"] = name
    checksum = hashlib.sha256(json.dumps(data).encode()).hexdigest()
    add("Deployment", name, "apps/v1", spec=dict(strategy=dict(type="Recreate"),
        selector=dict(matchLabels=labels), template=dict(spec=spec,
        metadata=dict(labels=labels, annotations={"config-hash": checksum}))))


service("prometheus", "prom/prometheus:v3.5.1", 9090, 65534, 512,
        {"prometheus.yml": (root/"prometheus.yml").read_text().replace("NODE_IP", ip),
         "kubelet.crt": cert},
        ["--config.file=/config/prometheus.yml", "--storage.tsdb.path=/data",
         "--storage.tsdb.retention.time=6h", "--storage.tsdb.retention.size=700MB"])
service("loki", "grafana/loki:3.6.3", 3100, 10001, 512,
        {"loki.yml": (root/"loki.yml").read_text()}, ["-config.file=/config/loki.yml"])
service("alloy", "grafana/alloy:v1.12.2", 12345, 473, 384,
        {"config.alloy": (root/"alloy.conf").read_text()},
        ["run", "--storage.path=/data", "--server.http.listen-addr=0.0.0.0:12345",
         "--disable-reporting", "/config/config.alloy"])
sources = [dict(name=name.title(), uid=name, type=name, access="proxy",
                url=f"http://{name}:{port}", isDefault=name=="prometheus")
           for name, port in [("prometheus", 9090), ("loki", 3100)]]
env = [dict(name="GF_"+key, value=value) for key, value in {
    "PATHS_DATA": "/data", "PATHS_PLUGINS": "/data/plugins",
    "ANALYTICS_REPORTING_ENABLED": "false", "ANALYTICS_CHECK_FOR_UPDATES": "false",
    "PLUGINS_PREINSTALL_DISABLED": "true", "USERS_ALLOW_SIGN_UP": "false"}.items()]
env.append(dict(name="GF_SECURITY_ADMIN_PASSWORD", valueFrom=dict(
    secretKeyRef=dict(name="grafana-admin", key="password"))))
service("grafana", "grafana/grafana:12.3.1", 3000, 472, 384,
        {"aegis.json": json.dumps(dashboard()),
         "sources.yaml": json.dumps(dict(apiVersion=1, datasources=sources)),
         "provider.yaml": json.dumps(dict(apiVersion=1, providers=[
             dict(name="AegisCloud", type="file", options=dict(path="/config"))]))},
        [], env, [dict(name="config", mountPath="/etc/grafana/provisioning/"+path,
                       subPath=key, readOnly=True) for key, path in [
            ("sources.yaml", "datasources/aegis.yaml"), ("provider.yaml", "dashboards/aegis.yaml")]])
print(json.dumps(dict(apiVersion="v1", kind="List", items=items)))
