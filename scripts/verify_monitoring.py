"""Verify the provisioned dashboard against a real, uniquely marked HTTP request."""
import subprocess
import time
import uuid
from pathlib import Path

import httpx

local = Path(__file__).resolve().parents[1] / ".local"
api = httpx.Client(base_url="http://127.0.0.1:3000/api/", timeout=15,
                   auth=("admin", (local / "grafana-password").read_text().strip()),
                   trust_env=False)
proxy = "datasources/proxy/uid/"
panels = api.get("dashboards/uid/aegis").raise_for_status().json()["dashboard"]["panels"]
assert len(panels) == 7


def metric(query):
    response = api.get(proxy+"prometheus/api/v1/query", params={"query": query})
    return [float(row["value"][1]) for row in response.raise_for_status().json()["data"]["result"]]


def expression(panel):
    return panel["targets"][0]["expr"]


def request(marker):
    output = subprocess.check_output([
        "kubectl", "--kubeconfig", str(local/"kubeconfig"), "--context", "kind-aegis",
        "-n", "aegis-lab", "exec", "deploy/demo", "--", "wget", "-T", "5", "-qO-",
        "http://demo/cgi-bin/request?"+marker], text=True, timeout=15)
    assert output.strip() == "AegisCloud"


counter = expression(panels[0])
request("warmup")
for _ in range(20):
    baseline = metric(counter)
    if baseline and metric("sum(up)") == [4]:
        break
    time.sleep(3)
else:
    raise RuntimeError(f"Check Alloy and scrape targets: {baseline=} {metric('up')=}")

marker = uuid.uuid4().hex
request(marker)
print("Requested", marker, "baseline", baseline)
for _ in range(24):
    logs = api.get(proxy+"loki/loki/api/v1/query_range", params={
        "query": expression(panels[-1]) + ' |= "' + marker + '"', "since": "5m"})
    rows = logs.raise_for_status().json()["data"]["result"]
    values = [metric(expression(panel)) for panel in panels[:-1]]
    if (any(marker in line for row in rows for _, line in row["values"])
            and all(values) and values[0][0] > baseline[0] and values[1] == [4]):
        for panel, value in zip(panels, values):
            print(panel["title"], value[0])
        print("Matched Loki marker", marker)
        break
    time.sleep(3)
else:
    raise RuntimeError(f"Dashboard verification failed: {values=} {len(rows)=}")
