# AegisCloud test report

**24 December 2026 · Apple M4 · 16 GiB RAM · macOS 27.2.1 · ARM64**

Kind ran Kubernetes 1.37.0 inside Colima with four virtual CPUs, 6 GiB of RAM and a 24 GiB virtual disk. FastAPI and the test client ran on the Mac. At the initial idle inspection Docker reported 1.663 GiB for the Kind node, 25.5 MiB for PostgreSQL and 62.47 MiB for MinIO. This is a point sample. It excludes macOS processes and VM overhead.

## Request latency

All 400 measured requests passed response checks. The largest p95 change was on the demo request through the Kubernetes service proxy. Its p95 rose from 7.195 to 16.065 ms while the single serving pod was under CPU load.

| Endpoint | Baseline p50 | Baseline p95 | Loaded p50 | Loaded p95 |
|---|---:|---:|---:|---:|
| Demo via Kubernetes proxy | 4.298 ms | 7.195 ms | 3.367 ms | 16.065 ms |
| API health | 2.018 ms | 3.462 ms | 1.512 ms | 3.730 ms |
| Event history | 9.725 ms | 11.967 ms | 8.642 ms | 9.885 ms |
| Live inventory | 36.147 ms | 38.288 ms | 35.830 ms | 37.764 ms |

[Baseline samples](docs/results/baseline.json) · [Loaded samples](docs/results/load.json) · [Benchmark code](scripts/benchmark.py)

Each row uses 50 sequential requests per scenario, following three warmups. The client reused connections and waited 35 ms after each request. Latency includes HTTP transport and response transfer, excluding the validation step. Percentiles use the nearest rank. The loaded pass began eight seconds into the 55-second CPU exercise and ended before scale-up. Only the demo container received the additional CPU work.

Inventory was the slowest endpoint in both passes. It starts a kubectl process and reads four resource types. A follow-up experiment could compare this with a watch-backed cache and measure the cost in data freshness. This short run cannot establish throughput, an availability objective or a causal improvement for endpoints with slightly lower loaded timings.

## Scaling and recovery

| Experiment | Observed result |
|---|---|
| CPU load | At scale-up, 56m of CPU against a 10m request. Three replicas ready at 30.5 s. |
| Scale-down | Three to two to one replica. HTTP verified at 137.1 s from start, roughly 82 s after load ended. |
| Isolated exit and memory allocation | Exit code 42, one restart, ready 3.2 s after pod creation. Metrics Server reported 12,880 KiB at 23.98 s under a 24 MiB cap. |
| Delete one demo pod | Replacement UID and successful service response after 1.18 s. |
| Liveness failure | Moving the index file caused HTTP 404. The kubelet restarted the container in the same pod. HTTP passed at 43.23 s. |
| Failed rollout | The new readiness path failed. The previous replica remained available. The worker restored the verified template and the drill confirmed HTTP at 36.89 s. |

[Selected PostgreSQL events with timestamps](docs/results/recovery.json) · [Repeat the evaluation](TESTING.md#final-integration-run)

The probe results measure time from starting each drill until verification. They include polling and command overhead. The rollout time is not downtime. The observer recorded a progress deadline breach, an applied rollback and a verified recovery. The drill fallback did not run. The bounded memory exercise ran in a separate pod during HPA cooldown. It did not provoke a node-wide memory shortage.

The anomaly detector flagged CPU during the load exercise. A memory warning also appeared during rollout recovery. A warning indicates deviation from the recent baseline. It does not prove a fault. The [synthetic evaluation](TESTING.md#phase-6-checks) is separate.

## Disaster recovery

| Same encrypted set | Verification time | PostgreSQL snapshot age | Grafana snapshot age |
|---|---:|---:|---:|
| MinIO via administrator console | 1.55 s | 0.63 s | 1.31 s |
| Mac copy via local command | 1.50 s | 110.50 s | 111.18 s |

Verification restored PostgreSQL in an isolated container, compared row counts and checksums for four tables, and checked SQLite in memory. Snapshot age was measured at the start of each drill. These figures exclude VM rebuild and operational cutover. They do not establish a guaranteed recovery time or recovery point. See [backup scope](RECOVERY.md).

## Final checks

- 22 Python tests passed, including percentile recalculation from the published samples. Two dependency deprecation warnings remain.
- Six Playwright cases passed in Chrome. The incident review test intercepted its write. Snapshot and backup tests used the live API.
- All four Prometheus targets were available. Grafana returned the seven panel queries, including a matching Loki request marker.
- All 13 expected Kubernetes permission decisions passed. Terraform found zero drift before and after the campaign.
- The demo finished at revision 8 with one ready replica. The hosted workflow was not run.
