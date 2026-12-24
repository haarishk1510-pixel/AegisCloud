"""One intentional container exit and a bounded tmpfs allocation on an isolated test pod."""
import json
import subprocess
import time
from pathlib import Path

from .drills import guard, lab
from .recovery import emit


def main():
    guard()
    manifest = Path(__file__).resolve().parents[1] / "infra/resource-drill.yaml"
    start = time.monotonic()
    name = lab("create", "-f", str(manifest), "-o", "name")
    try:
        seen = None
        while time.monotonic() - start < 100:
            state = json.loads(lab("get", name, "-o", "json"))["status"]
            containers = state.get("containerStatuses") or []
            if containers:
                web = containers[0]
                failure = web.get("lastState", {}).get("terminated", {})
                if failure.get("exitCode") == 42 and web["ready"]:
                    if seen is None:
                        seen = round(time.monotonic() - start, 2)
                    try:
                        raw = lab("get", "--raw", "/apis/metrics.k8s.io/v1beta1/namespaces/"
                                  "aegis-lab/pods/" + name.split("/")[1])
                    except subprocess.CalledProcessError:
                        time.sleep(2)
                        continue
                    memory = json.loads(raw)["containers"][0]["usage"]["memory"]
                    if memory.endswith("Ki") and int(memory[:-2]) >= 12288:
                        emit("resource_drill_verified", exit_code=42, restarts=web["restartCount"],
                             ready_from_creation_s=seen, memory=memory,
                             sample_from_creation_s=round(time.monotonic()-start, 2))
                        return
            time.sleep(1)
        raise RuntimeError("Did not verify both restart and memory allocation")
    finally:
        lab("delete", name, "--wait=false", "--ignore-not-found")


if __name__ == "__main__":
    main()
