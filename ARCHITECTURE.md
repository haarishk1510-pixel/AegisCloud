# Local architecture proposal

The M4 has 16 GiB shared memory. Start with 4 virtual CPUs, 6 GiB RAM and a 24 GiB virtual disk for Colima. Use native ARM64 images and one Kind control-plane node that also runs workloads. Check actual VM use and host free space before adding services. Aim to preserve 20 GiB host disk headroom. Run scans and browser tests sequentially and stop optional services between demos.

```mermaid
flowchart LR
  UI[React console] -->|loopback HTTP| API[FastAPI on Mac]
  API -->|SQL| DB[(PostgreSQL)]
  API -->|read status and watch events| K[Kubernetes API]
  API -->|PromQL| P[Prometheus]
  P -->|scrape| W[Demo workload]
  G[Grafana] --> P
  G --> L[Loki]
  A[Alloy] -->|pod logs| L
  M[Metrics Server] -->|resource metrics| H[HPA]
  H -->|replicas| W
  R[Recovery worker] -->|bounded rollback| K
  R --> DB
  P -->|samples via query| ML[Isolation Forest worker]
  ML --> DB
  DB -->|scheduled dump| B[Backup job]
  V[Demo data volume] -->|consistent archive| B
  B -->|S3 API| S[(MinIO)]
```

## Placement and ownership

- Run React with TypeScript and Tailwind and a single FastAPI process on the host during development. Proxy browser requests through one origin. Use loopback-only port forwards for cluster services. Keep PostgreSQL and MinIO on separate persistent Colima volumes outside Kind so cluster recreation can be tested. VM loss still threatens both copies. Export a verified copy to the Mac before VM replacement.
- Put the demo in aegis-lab and telemetry in aegis-monitoring. Begin with short retention (6 hours for metrics, 24 hours for logs). Collect node and pod metrics from kubelet, deployment state from the Kubernetes API and request latency from the demo. Show unknown or stale readings explicitly. Choose a policy-enforcing network plugin before testing isolation.
- Kubernetes restarts unhealthy containers and replaces missing pods. Readiness controls traffic. The custom worker will record failed rollouts, restore a known good revision once, verify readiness and HTTP success, then escalate persistent failure. HPA owns replica count. Terraform must avoid resetting it.
- Use separate read and action identities. Restrict mutations to the demo namespace and approved operations. Require administrator access for changes and record actor, time and outcome. Keep drill permissions separate. Use a labeled test dataset for anomaly evaluation and reserve live incident claims for observed events.
- Terraform modules will own durable namespace and policy configuration. Versioned manifests own workloads. Review drift plans before applying. Hosted CI may verify a disposable cluster only. Local deployment remains explicit.

## AWS learning map

| Local component | Comparable AWS role |
|---|---|
| Kind and Colima compute | EKS and EC2 worker nodes |
| PostgreSQL | RDS for PostgreSQL |
| MinIO | S3 |
| Prometheus, Grafana and Loki | Managed Service for Prometheus, Managed Grafana and CloudWatch Logs |
| Kubernetes access controls | EKS access management and Kubernetes RBAC |

This single-machine design shares a failure domain. It cannot demonstrate multi-zone availability or survival of total disk loss. No AWS resources will be created.

## Phase 4 deployment

Prometheus v3.5.1 scrapes four targets every 15 seconds. It reads CPU, working memory and network counters directly from the Kind kubelet over TLS using its public certificate chain and nodes/metrics read permission. The other targets are Prometheus itself, Loki 3.6.3 and Alloy v1.12.2. Prometheus retention is six hours with a 700 MB size setting. Loki uses a 24-hour retention policy with asynchronous compaction.

Alloy discovers demo pods using namespace-scoped access to pods and logs. A request to /cgi-bin/request emits a bounded marker. Alloy counts matching log lines and forwards logs to Loki. The counter can reset or replay during collector restarts. It excludes root requests and readiness probes. No latency instrumentation yet.

Grafana 12.3.1 queries both backends from inside Kubernetes. Only the Grafana port is forwarded to the Mac. Internal metrics and log endpoints trust the isolated lab network. Network policy enforcement is pending. Avoid sending private information as request markers.
