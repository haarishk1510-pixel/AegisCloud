"""Single local observer for the dedicated Kind demo. No user-selected targets."""
import json
import subprocess
import time

import psycopg

from .storage import LOCAL, event


def lab(*args):
    return subprocess.run(["kubectl", "--kubeconfig", str(LOCAL/"kubeconfig"),
                           "--context", "kind-aegis", "-n", "aegis-lab",
                           "--request-timeout=6s", *args], timeout=10, check=True,
                          capture_output=True, text=True).stdout.strip()


def guard():
    server = lab("config", "view", "--minify", "-o", "jsonpath={.clusters[0].cluster.server}")
    if not server.startswith("https://127.0.0.1:") or lab(
            "get", "nodes", "-o", "name") != "node/aegis-control-plane":
        raise RuntimeError("Expected the local single-node Aegis cluster")


def http_ok():
    try:
        return lab("exec", "deploy/demo", "--", "wget", "-q", "-T", "3", "-O",
                   "-", "http://demo/") == "AegisCloud"
    except subprocess.SubprocessError:
        return False


def complete(d):
    spec, status = d["spec"], d["status"]
    return (status.get("observedGeneration") == d["metadata"]["generation"]
            and all(status.get(key, 0) == spec["replicas"] > 0
                    for key in ("replicas", "updatedReplicas", "availableReplicas")))


def expired(d):
    return (d["status"].get("observedGeneration") == d["metadata"]["generation"]
            and any(c["type"] == "Progressing" and c["status"] == "False"
                    and c["reason"] == "ProgressDeadlineExceeded"
                    for c in d["status"].get("conditions", [])))


def emit(kind, **details):
    event(kind, **details)
    print(json.dumps(dict(kind=kind, **details)), flush=True)


class Observer:
    def __init__(self):
        self.good = self.replicas = self.incident = self.rollback = None
        self.uid = None

    def tick(self):
        d = json.loads(lab("get", "deploy/demo", "-o", "json"))
        meta, spec = d["metadata"], d["spec"]
        if self.uid and meta["uid"] != self.uid:
            raise RuntimeError("Deployment identity changed. Recheck the lab.")
        self.uid = meta["uid"]
        count = spec["replicas"]
        template = spec["template"]
        if self.replicas != count:
            emit("baseline" if self.replicas is None else "replicas_changed",
                 previous=self.replicas, replicas=count)
            self.replicas = count

        if (self.replicas == count and self.good == template and not self.incident
                and d["status"].get("availableReplicas", 0) > 0
                and not complete(d) and not expired(d) and http_ok()):
            return
        if complete(d) and http_ok():
            if self.incident is not None:
                emit("recovered", seconds_since_detection=round(time.monotonic()-self.incident, 2),
                     recovery="worker rollback" if self.rollback else "without worker mutation")
            if self.good != template:
                emit("verified", revision=meta["annotations"]["deployment.kubernetes.io/revision"])
            self.good = template
            self.incident = self.rollback = None
            return

        if self.incident is None:
            emit("degraded", available=d["status"].get("availableReplicas", 0), desired=count)
            self.incident = time.monotonic()
        if self.rollback:
            if self.rollback != "escalated" and time.monotonic()-self.rollback > 75:
                emit("manual_review", reason="rollback verification timeout")
                self.rollback = "escalated"
            return
        if expired(d) and self.good and template != self.good:
            # A concurrent edit invalidates the patch. Never change HPA-owned replicas.
            patch = [{"op": "test", "path": "/metadata/resourceVersion",
                      "value": meta["resourceVersion"]},
                     {"op": "replace", "path": "/spec/template", "value": self.good}]
            emit("deadline_exceeded", generation=meta["generation"])
            lab("patch", "deploy/demo", "--type=json", "-p", json.dumps(patch))
            self.rollback = time.monotonic()
            emit("rollback_applied", generation=meta["generation"])


def main():
    guard()
    observer = Observer()
    while True:
        try:
            observer.tick()
        except (subprocess.SubprocessError, psycopg.Error) as error:
            print(json.dumps({"error": type(error).__name__}), flush=True)
        time.sleep(2)


if __name__ == "__main__":
    main()
