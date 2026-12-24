# AegisCloud progress

Phases 1 through 5 complete. Phase 6 partially implemented. Phase 7 console implemented. Phase 8 locally verified. Phase 9 verified locally. Phase 10 verified locally.

## Baseline

Empty workspace initialized as a Git repository. macOS 27.2.1, Mac16,12, Apple M4 arm64, 10 cores, 16 GiB RAM, hardware virtualization enabled, 72 GiB available. Hardware inspection required a read outside the sandbox.

Homebrew 7.0.21, Git 2.56.1, gh 2.93.0, Docker CLI 29.9.2 and kubectl 1.36.1 installed. Docker desktop-linux daemon unreachable. Node 24.14.0, npm 11.9.0, Python 3.13.11, FastAPI 0.162.0, pytest 9.1.1 and scikit-learn 1.8.0 detected.

Initially absent from PATH were Colima, Lima, Kind, Helm, Terraform, Trivy, Checkov, Playwright, psql, Prometheus, Grafana, Loki and MinIO. Runtime compatibility still requires live tests.

## Roadmap and exit criteria

1. Inspect host and plan architecture. Verified hardware, CLI inventory, Bash syntax and inventory exit 0. Readiness exited 1 as expected without Colima and Kind.
2. Create dedicated VM and single-node cluster. Verify engine, API, node, DNS and demo HTTP response.
3. Connect FastAPI and PostgreSQL. Compare API inventory to kubectl and test persistence, authorization and errors with pytest.
4. Scrape metrics and ship logs. Trace a real request through Prometheus, Grafana and Loki.
5. Verify native recovery, failed rollout rollback and HPA scale-up and down in bounded lab drills. Record timings.
6. Test role and network isolation, scan images and configuration, measure anomaly false positives on labeled samples.
7. Build responsive React console. Test both themes, roles, live charts, topology, incident and management flows with Playwright.
8. Validate Terraform, detect controlled drift and verify CI builds, tests, scans and disposable deployment.
9. Schedule backups and restore database and volume into isolated targets. Compare checksums and measure recovery time and data gap.
10. Run all failure scenarios, benchmark resource use, review documentation and prepare repository for publication.

## Phase 2 results

Completed. Homebrew installed Colima 0.10.3, Lima 2.3.1 and Kind 0.33.0. The aegis VM runs ARM64 Docker 29.5.2 with 4 CPUs, 6 GiB memory and a 24 GiB disk. Default Docker context remained desktop-linux. Kind created one Kubernetes 1.37.0 node. API readyz returned ok, node Ready and CoreDNS rollout passed. Demo deployment rolled out, DNS returned 10.96.43.38 and in-cluster HTTP returned AegisCloud. The service address can change.

VM left running.

## Phase 3 results

Complete. PostgreSQL 17 on aegis-pg17 and loopback FastAPI service configured. Verified one Ready node, one running demo pod, one available deployment and one service against kubectl. Three pytest cases passed. Live viewer write denial, admin creation and exact retrieval of snapshot 1 after a database restart passed. See [tests](TESTING.md).

## Phase 4 results

Complete. Four running monitoring pods with zero restarts at inspection and four bound persistent claims. All seven Grafana panel queries verified through the API. A marked HTTP request increased the Alloy counter and appeared in Loki. Backend health returned ok and three regression tests passed with two existing warnings. The Kind node used roughly 1.05 GiB at inspection. See [setup](SETUP.md) and [verification](TESTING.md).

## Phase 5 results

Complete. Metrics Server v0.8.1, HTTP probes, bounded CPU HPA, host recovery observer and authenticated event history verified. The demo scaled 1 → 3 → 2 → 1. Native replacement, native restart and custom failed rollout recovery passed. See [measured drill results](TESTING.md#phase-5-drills). Seven pytest cases passed with two existing warnings. API inventory matched kubectl and snapshot 2 was saved.

## Phase 6 implementation

Scoped runtime RBAC, owner-only renewable credentials, demo network policy, access-denial history, admin reporting and live anomaly detection implemented. The recovery worker still holds its verified template in memory. Fourteen offline tests passed with two existing warnings. Synthetic evaluation flagged 30/30 injected spikes with 3/60 false alerts. The policy test client was blocked and removed. All four monitoring targets and the Grafana/Loki trace passed after the changes.

Partial scope. Trivy vulnerability scanning and Checkov misconfiguration scanning are not implemented.

Live sample 17 scored normal against 16 previous measurements (0.000993 CPU cores, 368640 bytes working memory, 3.04 ms proxy latency). All 13 RBAC checks and the API audit check passed. Refresh the eight-hour Kubernetes credentials with `.venv/bin/python scripts/access.py`.

## Phase 7 results

The user approved proceeding with the console while Phase 6 scanning remains outstanding. The production React build runs on the FastAPI origin. Seven views provide live inventory, selectable charts, topology, deployment status, incidents, security reporting, snapshot history and event logs. The collector now records network I/O. Administrator actions include inventory capture and event acknowledgement. No cluster mutations or database restore actions are exposed in the browser.

TypeScript and Vite built successfully. Five Playwright cases passed across runs and 15 pytest tests passed. Two real inventory snapshots were created during verification. The API, collector and observer were left running.

## Phase 8 results

The Terraform lab module adopted the two existing namespaces and both lab NetworkPolicies. Only project labels changed during adoption. Confirmed drift detection, repair and zero final changes. The Dockerfile packages the existing demo startup code. Both the temporary cluster and the permanent lab passed delivery checks. The [workflow](.github/workflows/verify.yml) passed actionlint and its project scripts ran locally. No Git remote is configured, so no hosted run, push or publication occurred. Trivy and Checkov remain outside the workflow. See [delivery](DELIVERY.md) and [test evidence](TESTING.md#phase-8-verification).

## Phase 9 results

MinIO was built in Colima from the pinned upstream source release after public image and binary downloads failed. The encrypted backup scheduler is running. Two sets were created. Three isolated restore drills passed across the MinIO and Mac copies. The MinIO restart preserved the first object. The source PostgreSQL instance remained online. All temporary helper pods and test databases were removed.

The admin dashboard supports backup creation, test restores and verification history. Local checks passed 19 Python tests, the production frontend build and the live Playwright backup test. The scheduler requires a running process. One full six-hour interval has not yet been observed. See [scope and recovery](RECOVERY.md) and [measured results](TESTING.md#phase-9-recovery-drills).


## Phase 10 results

The local integration and portfolio campaign finished on 24 December 2026. The Python suite passed 22 tests, six Playwright cases passed, and the benchmark validated 400 requests. Verified bounded CPU and memory exercises, container restart, pod replacement, failed rollout rollback and both encrypted restore sources. The demo finished with one ready replica and Terraform reported zero drift.

[Benchmark report](BENCHMARKS.md) · [Raw recovery observations](docs/results/recovery.json) · [Portfolio walkthrough](docs/PORTFOLIO.md) · [Troubleshooting](TROUBLESHOOTING.md)

The repository is prepared locally. No remote, publication, hosted workflow result or license selection is implied. Phase 6 scanning remains outside the implementation. The single-node lab, manual credential renewal, memory-only rollback baseline and local-only recovery copies remain limitations.
