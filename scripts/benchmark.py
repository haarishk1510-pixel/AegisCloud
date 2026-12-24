"""Sequential, bounded latency samples for the local console and demo."""
import argparse
import base64
import json
import math
import ssl
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

LOCAL = Path(__file__).resolve().parents[1] / ".local"


def measure(client, path, check):
    samples = []
    failures = 0
    for i in range(53):
        start = time.perf_counter()
        try:
            response = client.get(path).raise_for_status()
            ms = 1000 * (time.perf_counter() - start)
            if not check(response):
                raise ValueError("Invalid response")
            if i >= 3:
                samples.append(round(ms, 3))
        except (ValueError, httpx.HTTPError, KeyError):
            if i >= 3:
                failures += 1
        time.sleep(.035)
    ordered = sorted(samples)
    return dict(failures=failures, samples_ms=samples, **{
        f"p{p}_ms": ordered[math.ceil(len(ordered)*p/100)-1] if ordered else None
        for p in (50, 95)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=["baseline", "load"])
    scenario = parser.parse_args().scenario
    config = json.loads((LOCAL/"aegis-telemetry").read_text())
    cluster = config["clusters"][0]["cluster"]
    if not cluster["server"].startswith("https://127.0.0.1:"):
        raise SystemExit("Expected the local cluster")
    ca = base64.b64decode(cluster["certificate-authority-data"]).decode()
    results = {}
    report = dict(start=datetime.now(timezone.utc).isoformat(), scenario=scenario, results=results)
    with httpx.Client(base_url=cluster["server"], verify=ssl.create_default_context(cadata=ca),
                      headers={"Authorization": "Bearer "+config["users"][0]["user"]["token"]},
                      trust_env=False, timeout=3) as proxy:
        results["demo"] = measure(proxy, "/api/v1/namespaces/aegis-lab/services/demo:80/proxy/",
                                  lambda r: r.text.strip() == "AegisCloud")
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=10, trust_env=False,
                      headers={"Authorization": "Bearer "+(LOCAL/"viewer.token").read_text().strip()}) as api:
        results["health"] = measure(api, "/health", lambda r: r.json()["status"] == "ok")
        results["events"] = measure(api, "/api/events", lambda r: isinstance(r.json(), list))
        results["inventory"] = measure(api, "/api/inventory", lambda r: r.json()["namespace"] == "aegis-lab")
    report["end"] = datetime.now(timezone.utc).isoformat()
    print(json.dumps(report, indent=2))
    if any(item["failures"] for item in results.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
