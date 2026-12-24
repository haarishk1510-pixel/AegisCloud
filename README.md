# AegisCloud
Autonomous Cloud Infrastructure Management Platform

[Open the local console](http://127.0.0.1:8000/) · [Build and sign in](SETUP.md#phase-7-console)

A ₹0 local lab for learning how to run and recover containerized applications. The first MVP will show one real workload, its availability and the outcome of a recovery drill on a Mac. See [current progress and phase gates](PROJECT_STATUS.md) before trying to run it.

- [Inspect your Mac and check readiness](SETUP.md)
- [Architecture, resource budget and AWS mapping](ARCHITECTURE.md)

No hosted infrastructure, credit card or cloud account is required. GitHub Actions will be optional and local checks will remain the default.

The [local API](API.md) now reads live cluster inventory and saves PostgreSQL snapshots. See [verification instructions](TESTING.md).

[Local Grafana dashboard](http://127.0.0.1:3000/d/aegis) shows demo CPU, memory, network, request logs and collector status. See [monitoring setup](SETUP.md#phase-4-monitoring) for access.

[Recovery and autoscaling](SETUP.md#phase-5-recovery-and-autoscaling) combine Kubernetes probes and HPA with a local rollback observer. See [failure drill results](TESTING.md#phase-5-drills).

[Local security controls](SECURITY.md) cover the three runtime identities, demo namespace isolation and access reporting. Follow [collector setup](SETUP.md#phase-6-access-and-anomaly-collector) to enable live CPU, memory and service-proxy latency scoring.

[Terraform and delivery](DELIVERY.md) explains ownership, drift checks, disposable CI and release to the permanent lab. Run `bash scripts/check.sh` for local validation.

[Backup and recovery](RECOVERY.md) covers the six-hour scheduler, encrypted MinIO and Mac copies, and isolated restore drills available through the administrator console.
