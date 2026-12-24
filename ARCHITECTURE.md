# AegisCloud architecture

The tested host has an Apple M4 and 16 GiB of shared memory. A dedicated Colima VM uses four virtual CPUs, 6 GiB of memory and a 24 GiB virtual disk. One ARM64 Kind node runs the control plane and all pods.

```mermaid
flowchart LR
  subgraph Host[macOS]
    UI[React console] -->|same origin| API[FastAPI]
    R[Recovery worker]
    ML[Telemetry and anomaly worker]
    B[Backup scheduler]
    Copy[Encrypted copy]
  end
  subgraph VM[Colima]
    DB[(PostgreSQL)]
    S[(MinIO)]
    subgraph Kind[Kind]
      K[Kubernetes API] --> W[Demo deployment]
      W -->|container logs| A[Alloy]
      A --> L[Loki]
      G[Grafana] --> L
      G --> P[Prometheus]
      P -->|resource counters| C[Kubelet]
      P -->|log counters| A
      C --> M[Metrics Server]
      M --> H[HPA]
      H -->|replicas| W
    end
  end
  API -->|inventory| K
  API -->|SQL| DB
  API -->|admin jobs| B
  R -->|observe and roll back| K
  R -->|events| DB
  ML -->|service proxy| K
  K -->|queries| P
  ML -->|measurements and alerts| DB
  DB -->|read-only snapshot| B
  G -->|SQLite backup| B
  B --> S
  B --> Copy
```

## Ownership

The host runs the API, recovery observer, scheduler and telemetry worker as separate processes. The UI reads the inventory on demand and gets historical data from PostgreSQL. The observer uses the demo service proxy to verify the response body. Grafana has its own port forward and storage. MinIO and PostgreSQL use separate Docker volumes outside Kind.

Terraform manages the namespaces and the lab network policies. Kubernetes manifests define workloads. The HPA owns replica count. Administrator scripts provision scoped service accounts. No hosted runner connects to the permanent lab.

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

Alloy discovers demo pods using namespace-scoped access to pods and logs. A request to /cgi-bin/request emits a bounded marker. Alloy counts matching log lines and forwards logs to Loki. The counter can reset or replay during collector restarts. It excludes root requests and readiness probes. The telemetry worker measures end-to-end proxy latency independently of the log counter.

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
