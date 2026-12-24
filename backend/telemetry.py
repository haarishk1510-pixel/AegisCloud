"""Collect fresh resource and end-to-end service measurements in the local lab."""
import base64
import json
import math
import ssl
import time

import httpx
import psycopg

from .storage import LOCAL, connect

CPU = 'sum(rate(container_cpu_usage_seconds_total{namespace="aegis-lab",container="web"}[1m]))'
MEM = 'sum(container_memory_working_set_bytes{namespace="aegis-lab",container="web"})'
PROM = "/api/v1/namespaces/aegis-monitoring/services/prometheus:9090/proxy/api/v1/query"
DEMO = "/api/v1/namespaces/aegis-lab/services/demo:80/proxy/"


def sample():
    config = json.loads((LOCAL/"aegis-telemetry").read_text())
    cluster = config["clusters"][0]["cluster"]
    ca = base64.b64decode(cluster["certificate-authority-data"]).decode()
    token = config["users"][0]["user"]["token"]
    with httpx.Client(base_url=cluster["server"], timeout=4, trust_env=False,
                      verify=ssl.create_default_context(cadata=ca),
                      headers={"Authorization": "Bearer "+token}) as client:
        def query(expr):
            rows = client.get(PROM, params={"query": expr}).raise_for_status().json()["data"]["result"]
            if not rows or not math.isfinite(value := float(rows[0]["value"][1])):
                raise ValueError("No fresh measurement")
            return value

        if query('up{job="kubelet"}') != 1:
            raise ValueError("Kubelet unavailable")
        cpu, memory = query(CPU), query(MEM)
        traffic = []
        for direction in ("receive", "transmit"):
            try:
                traffic.append(query('sum(rate(container_network_' + direction +
                                     '_bytes_total{namespace="aegis-lab"}[2m]))'))
            except (ValueError, httpx.HTTPError):
                traffic.append(None)
        start = time.perf_counter()
        if client.get(DEMO).raise_for_status().text.strip() != "AegisCloud":
            raise ValueError("Unexpected service response")
        latency = (time.perf_counter()-start)*1000
    with connect() as db:
        db.execute("INSERT INTO measurements(cpu_cores,memory_bytes,latency_ms,rx_bps,tx_bps) VALUES (%s,%s,%s,%s,%s)",
                   (cpu, memory, latency, *traffic))
    print(json.dumps(dict(cpu_cores=cpu, memory_bytes=memory, latency_ms=latency)), flush=True)


if __name__ == "__main__":
    while True:
        try:
            sample()
            from .detection import evaluate
            print(json.dumps(evaluate()), flush=True)
        except (httpx.HTTPError, ValueError, OSError, psycopg.Error) as exc:
            print(json.dumps(dict(sample_failed=type(exc).__name__)), flush=True)
        time.sleep(15)
