"""Opt-in drills for the Aegis demo only. Run one at a time with the observer active."""
import argparse
import json
import subprocess
import time

from .recovery import complete, emit, http_ok, lab as scoped_lab


def lab(*args):
    return scoped_lab(*args, identity="kubeconfig")


def guard():
    server = lab("config", "view", "--minify", "-o", "jsonpath={.clusters[0].cluster.server}")
    if not server.startswith("https://127.0.0.1:") or lab(
            "get", "nodes", "-o", "name") != "node/aegis-control-plane":
        raise RuntimeError("Expected the local single-node Aegis cluster")


def get(resource):
    return json.loads(lab("get", resource, "-o", "json"))


def ready():
    d = get("deploy/demo")
    if not complete(d) or d["spec"]["replicas"] != 1 or not http_ok():
        raise RuntimeError("Wait for one healthy demo replica")
    return d


def load():
    hpa = get("hpa/demo")["spec"]
    if hpa["maxReplicas"] != 3 or hpa["scaleTargetRef"]["name"] != "demo":
        raise RuntimeError("Unexpected HPA configuration")
    start = time.monotonic()
    # The inner timeout also bounds CPU use if the host process disconnects.
    try:
        lab("exec", "deploy/demo", "--", "sh", "-c",
            "timeout 55 yes >/dev/null </dev/null 2>&1 &")
    except subprocess.SubprocessError:
        raise RuntimeError("Could not start bounded load") from None
    peak = 1
    while time.monotonic()-start < 240:
        d = get("deploy/demo")
        count = d["spec"]["replicas"]
        cpu = get("hpa/demo").get("status", {}).get("currentMetrics", [])
        elapsed = round(time.monotonic()-start, 1)
        print(elapsed, count, cpu, flush=True)
        if complete(d) and count > peak:
            peak = count
            emit("scale_up_verified", replicas=count, seconds=elapsed, metrics=cpu)
        if elapsed > 55 and peak > 1 and count == 1 and complete(d) and http_ok():
            emit("scale_down_verified", peak=peak, seconds_from_start=elapsed)
            return
        time.sleep(5)
    raise RuntimeError("Scaling cycle incomplete")



def pod():
    pods = json.loads(lab("get", "pods", "-l", "app=demo", "-o", "json"))["items"]
    return next((p for p in pods if not p["metadata"].get("deletionTimestamp")), None)


def probe_failure(mode, initial):
    original = pod()
    name = original["metadata"]["name"]
    start = time.monotonic()
    path = "/spec/template/spec/containers/0/readinessProbe/httpGet/path"
    marker = "/missing-aegis-drill"
    if mode == "pod":
        lab("delete", "pod", name, "--wait=false")
    elif mode == "liveness":
        lab("exec", name, "--", "mv", "/www/index.html", "/www/disabled")
    else:
        lab("patch", "deploy/demo", "--type=json", "-p", json.dumps([
            dict(op="test", path="/metadata/resourceVersion",
                 value=initial["metadata"]["resourceVersion"]),
            dict(op="replace", path=path, value=marker)]))
    detected = None
    try:
        while time.monotonic()-start < 115:
            d = get("deploy/demo")
            p = pod()
            elapsed = round(time.monotonic()-start, 2)
            if mode == "pod":
                changed = not p or p["metadata"]["uid"] != original["metadata"]["uid"]
                recovered = changed and p
            elif mode == "liveness":
                changed = not http_ok()
                recovered = (p and p["metadata"]["uid"] == original["metadata"]["uid"]
                             and p["status"].get("containerStatuses", [{}])[0].get("restartCount", 0)
                             > original["status"]["containerStatuses"][0]["restartCount"])
            else:
                changed = d["spec"]["template"] != initial["spec"]["template"]
                recovered = not changed
            if detected is None and changed:
                detected = elapsed
                emit("drill_detected", drill=mode, seconds=elapsed)
            if detected is not None and recovered and complete(d) and http_ok():
                emit("drill_verified", drill=mode, detection_seconds=detected,
                     total_seconds=round(time.monotonic()-start, 2))
                return
            time.sleep(1)
        raise RuntimeError("Recovery not verified")
    finally:
        if mode == "rollout":
            current = get("deploy/demo")
            if (current["metadata"]["uid"] == initial["metadata"]["uid"]
                    and current["spec"]["template"]["spec"]["containers"][0]
                    ["readinessProbe"]["httpGet"]["path"] == marker):
                lab("patch", "deploy/demo", "--type=json", "-p", json.dumps([
                    dict(op="test", path=path, value=marker),
                    dict(op="replace", path=path, value="/")]))
                emit("drill_cleanup", drill=mode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["load", "pod", "liveness", "rollout"])
    mode = parser.parse_args().mode
    guard()
    initial = ready()
    if mode == "load":
        load()
    else:
        probe_failure(mode, initial)
