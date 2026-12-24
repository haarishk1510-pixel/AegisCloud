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
  V[Grafana SQLite volume] -->|consistent archive| B
  B -->|S3 API| S[(MinIO)]
```

## Placement and ownership

- Run React with TypeScript and Tailwind and a single FastAPI process on the host during development. Proxy browser requests through one origin. Use loopback-only port forwards for cluster services. Keep PostgreSQL and MinIO on separate persistent Colima volumes outside Kind so cluster recreation can be tested. VM loss still threatens both copies. Export a verified copy to the Mac before VM replacement.
- Put the demo in aegis-lab and telemetry in aegis-monitoring. Begin with short retention (6 hours for metrics, 24 hours for logs). Collect node and pod metrics from kubelet, deployment state from the Kubernetes API and request latency from the demo. Show unknown or stale readings explicitly. Choose a policy-enforcing network plugin before testing isolation.
- Kubernetes restarts unhealthy containers and replaces missing pods. Readiness controls traffic. The custom worker will record failed rollouts, restore a known good revision once, verify readiness and HTTP success, then escalate persistent failure. HPA owns replica count. Terraform must avoid resetting it.
- Use separate read and action identities. Restrict mutations to the demo namespace and approved operations. Require administrator access for changes and record actor, time and outcome. Keep drill permissions separate. Use a labeled test dataset for anomaly evaluation and reserve live incident claims for observed events.
- Terraform owns durable namespace and policy configuration. Versioned manifests own workloads. Review drift plans before applying. Hosted CI may verify a disposable cluster only. Local deployment remains explicit.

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

Grafana 12.3.1 queries both backends from inside Kubernetes. Only the Grafana port is forwarded to the Mac. Internal metrics and log endpoints trust the isolated lab network. Phase 6 restricts the demo namespace. The monitoring namespace remains internal. Avoid sending private information as request markers.

## Phase 5 control loops

- The kubelet checks HTTP liveness every five seconds and restarts the container after three consecutive failures. Readiness controls traffic. The Deployment's ReplicaSet creates replacements for lost pods.
- Metrics Server samples kubelet resources every 15 seconds. The HPA uses average CPU relative to the 10m request per container. Its 60% target means 6m per replica. It allows one to three replicas and waits through a 45-second stabilization window before removing at most one replica per 15 seconds. Prometheus independently records monitoring data.
- The host observer polls the fixed demo Deployment, checks the observed generation and replica counts, and fetches the expected HTTP response through the demo Service. A failed rollout must exceed its 35-second progress deadline before a rollback. A version check protects concurrent edits. The observer only replaces the pod template, leaves scaling to Kubernetes and records a manual review event if rollback verification exceeds 75 seconds.
- The PostgreSQL lab_events table records observations, replica changes and drill outcomes. Event times are observation times. Polling may miss short transitions.

## Phase 6 data flow

The Python collector queries Prometheus through the Kubernetes API every 15 seconds plus collection time. It reads one-minute CPU rate in cores and working memory in bytes for the lab web container. It times an HTTP request over the warmed Kubernetes service proxy connection and checks the response body. Latency includes the proxy and local networking. Failed measurements are skipped instead of replaced with zero.

PostgreSQL stores each measurement. The detector uses up to 240 earlier samples within two hours and scores a held-out sample. Isolation Forest uses 64 trees and a fixed seed. For each signal, positive deviations use a median and scaled median absolute deviation with minimum spreads of 0.001 cores, 256 KiB and 1 ms. A three-spread increase with isolation score at least 0.55 produces a warning. Six and twelve spreads trigger high and critical alerts independently, including on previously constant signals. These thresholds are provisional.

Nearby recovery and scaling events from the preceding two minutes are linked by time only. The collector writes alert events and takes no corrective action. Historical measurement rows currently accumulate without automatic deletion.

## Phase 7 console

FastAPI serves the compiled React, TypeScript and Tailwind assets after the API routes. The browser holds a bearer token in memory and polls the same origin 15 seconds after each refresh. A failed refresh labels the previous result as stale. The API checks roles independently of the browser. Inventory comes from Kubernetes, history comes from PostgreSQL, and telemetry comes from the collector. The topology follows node assignments and app label matches in the demo namespace.

## Phase 8 infrastructure ownership

Terraform owns the two namespaces and lab network policies. Kubernetes manifests own the demo Deployment, Service and HPA. The role provisioning script owns the scoped service accounts and bindings. The monitoring renderer manages the monitoring workloads and claims. Terraform state remains local and untracked.

```mermaid
flowchart LR
  Git[Checkout] --> Checks[Tests and build]
  Checks --> CI[Temporary Kind cluster]
  CI --> Fresh[Apply isolated Terraform state]
  Fresh --> Smoke[Image rollout, DNS, HTTP and isolation]
  Smoke --> Cleanup[Delete temporary cluster]
  Mac[Local release] --> ChecksLocal[Tests and clean drift plan]
  ChecksLocal --> Load[Build and load demo image]
  Load --> Lab[Permanent Kind lab]
```

## Phase 9 recovery data flow

```mermaid
flowchart LR
  Timer[Six-hour scheduler] --> Job[Local backup worker]
  Admin[Admin console] --> Job
  PG[PostgreSQL snapshot] --> Job
  PVC[Grafana read-only volume] --> Job
  Job --> E[Authenticated encrypted archive]
  E --> M[MinIO volume in Colima]
  E --> H[Mac copy]
  H --> V[Recovery verifier]
  M --> V
  V --> Scratch[Network-isolated PostgreSQL]
  V --> SQLite[In-memory SQLite]
```

Recovery records use local files so a database outage does not require a write to the application database. The [recovery guide](RECOVERY.md) covers service dependencies and failure domains.
