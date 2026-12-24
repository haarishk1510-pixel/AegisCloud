# AegisCloud

A local Kubernetes operations console that monitors a demo service, detects unusual resource use and restores a previously healthy release after a failed rollout. Built and measured on an Apple M4 Mac with 16 GiB of memory. No cloud account or paid API is required.

[Setup](SETUP.md) · [Architecture and AWS mapping](ARCHITECTURE.md) · [Performance and recovery results](BENCHMARKS.md) · [Portfolio walkthrough](docs/PORTFOLIO.md)

![Live dashboard showing three ready pods and a CPU anomaly during the load drill](docs/images/desktop.png)

The screenshot captures a controlled 55-second CPU load. The **Critical** label is the detector's observation during that experiment. Kubernetes increased capacity from one to three ready pods in 30.5 seconds. [Mobile view](docs/images/phone.png)

## What runs here

| Responsibility | Implementation |
|---|---|
| Console and inventory | React, TypeScript and Tailwind served by FastAPI. Viewer and administrator roles, live charts, topology, searchable events and inventory snapshots. |
| Workload and recovery | Docker on Colima, single-node Kind, native probes and CPU autoscaling. A Python observer verifies HTTP responses and restores a known-good pod template on rollout timeout. |
| Observability | Prometheus, Grafana, Alloy and Loki. A scikit-learn Isolation Forest and deviation thresholds score CPU, memory and service-proxy latency. |
| Persistence | PostgreSQL 17 and encrypted backup sets in MinIO and on the Mac. Recovery drills compare table checksums and open Grafana's SQLite copy in memory. |
| Delivery | Terraform manages two namespaces and network policies. A GitHub Actions workflow and local scripts build the demo image and exercise a disposable Kind cluster. |

## Try the lab

1. Follow the [first-run guide](SETUP.md#first-run) to create the dedicated cluster and start the services.
2. Open the [local console](http://127.0.0.1:8000/) and sign in with the generated viewer token. Choose a chart, inspect a pod and check the latest deployment.
3. With the recovery observer running, use the [guided demonstration](docs/PORTFOLIO.md) to see a failed rollout and verified recovery.
4. Review the [raw baseline](docs/results/baseline.json) and [loaded samples](docs/results/load.json) or [repeat the tests](TESTING.md#final-integration-run).

## Scope

This is a single-machine lab. The demo serves a small HTTP response. Horizontal scaling adds replicas on the same node. Losing the Mac can take out both backup locations. The observer keeps its verified baseline in memory and the scheduler requires a running process. Hosted GitHub Actions execution and vulnerability or misconfiguration scanning remain unverified or unimplemented. See [project status](PROJECT_STATUS.md) for details.

## Operator guides

- [Technology choices](docs/STACK.md) and [API reference](API.md)
- [Access controls](SECURITY.md) and [backup recovery](RECOVERY.md)
- [Infrastructure and delivery](DELIVERY.md) and [troubleshooting](TROUBLESHOOTING.md)
