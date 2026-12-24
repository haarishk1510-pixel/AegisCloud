# Backend verification

From the project root, run `.venv/bin/python -m pytest -q`. Tests use temporary credentials and simulated Kubernetes timeout and database failure conditions. No live cluster is needed.

With the demo, API and database running, execute `.venv/bin/python scripts/verify_api.py`. This checks authorization, compares four sets of resource names against kubectl, saves one real snapshot and retrieves it. Add `--restart-db` to briefly interrupt the dedicated database between writing and reading. Run only when the lab is idle.

Phase 3 verification passed all three pytest cases and the live restart check. Snapshot 1 matched after restart. FastAPI dependencies emitted deprecation warnings for OpenTelemetry logs and Starlette's httpx test client. The restart check does not test disaster recovery.

## Monitoring verification

With Grafana forwarded locally and the instrumented demo running, execute `.venv/bin/python scripts/verify_monitoring.py`. The script reads the provisioned dashboard through Grafana, sends a warmup and a uniquely marked request, checks four targets and six numeric panels, and searches Loki for that exact marker. Allow two minutes on a fresh deployment. The request counter appears after log traffic reaches Alloy.

The live check passed with a counter increase from 2 to 3, four targets up and matching marker 09a5bba068fb49cb8dce604a5f3fdd04. Demo working memory was 380928 bytes. This is a point sample, not a performance benchmark.

## Phase 5 drills

Run one command at a time with the observer running and the demo healthy. These commands change only the demo in aegis-lab and write measurements to the project database. Pod deletion and liveness failure can interrupt service. Keep other deployments and tests idle.

```sh
.venv/bin/python -m backend.drills load
.venv/bin/python -m backend.drills pod
.venv/bin/python -m backend.drills liveness
.venv/bin/python -m backend.drills rollout
```

Wait for the observer to verify recovery before starting another drill. If interrupted, inspect the demo and reapply the reviewed baseline with `bash scripts/demo.sh` if needed. The CPU process has a 55-second timeout inside the container. The rollout drill includes a fallback that removes its own invalid readiness path on timeout. The fallback did not run during the recorded test.

### Measured results on the local M4

| Drill | First drill observation | Verified outcome from start |
|---|---|---|
| 100m CPU-limited load | 69m sample at scale-up | 3 ready replicas at 25.5 s, back to 1 at 162.7 s |
| Delete one demo pod | Original UID gone or terminating at 0.10 s | Replacement and HTTP success at 1.23 s |
| Move the index file | HTTP failed at 0.12 s | Same pod, restart count increased and HTTP passed at 44.00 s |
| Invalid readiness path | Template change at 0.09 s | Restored template and HTTP passed at 36.95 s |

These are single-run wall times measured by polling. The first observation is not the controller detection time. The observer missed the short pod replacement between polls, but the drill recorded it. During liveness failure the HPA temporarily lacked a CPU reading for the unready pod. The failed rollout retained one available replica. PostgreSQL recorded the deadline breach, generation 7 rollback and successful worker verification 37.0 seconds after the observer flagged degradation.

## Phase 6 checks

Run `.venv/bin/python -m pytest -q -s` for the offline suite. The deterministic synthetic holdout trains on 120 samples, then evaluates 60 clean observations and 30 separately generated observations with one metric multiplied by four. The measured result was 3 false alerts out of 60 clean samples (5%) and 30 detected spikes out of 30. These results do not estimate real-world accuracy.

Run `bash scripts/verify_isolation.sh` to test the expected demo path, block an isolated client and remove it. Run `.venv/bin/python scripts/verify_phase6.py` after 17 live observations. This checks 13 expected permission decisions, reads inventory, intentionally generates one viewer denial, confirms admin reporting and requires a scored sample. The test denial is a real audit record.

## Phase 7 console

After building and starting the lab, run `cd frontend && npm test` with Google Chrome installed. The tests expect a ready node, telemetry and earlier verified and degraded events. Each full run creates one real inventory snapshot. To skip that write, use `npm test -- --grep-invert 'administrator saves'`. Screenshots and temporary artifacts stay in .local.

Five Playwright cases passed across runs, covering admin capture, viewer access, snapshot persistence, desktop and 390px mobile views, theme switching, topology, chart selection, event filtering, incident review controls and automatic refresh. The review UI test intercepts the write. A separate live PostgreSQL transaction confirmed review insertion and idempotence and was rolled back. The Python suite passed 15 tests with two existing dependency warnings.

## Phase 8 verification

The Mac ran actionlint 1.7.12, Terraform 1.17.3 validation, 15 passing Python tests and the Vite production build. Two existing Python deprecation warnings remain. A controlled namespace label change returned Terraform detailed exit code 2. Applying the one-label repair restored a zero-change plan.

The temporary aegis-ci cluster provisioned four Terraform resources, produced a clean second plan, accepted the HPA server dry run and deployed the locally built image. One HTTP startup request timed out before the retry passed. DNS, the root page, the logged request and network isolation passed. Cleanup removed only the temporary cluster.

The permanent release passed after correcting a kubectl summary command. The second deployment reported unchanged. The monitoring request matched Loki, all four scrape targets were up, the API returned live scored data and 13 RBAC checks passed. The hosted Linux job remains untested. See [delivery instructions](DELIVERY.md).

## Phase 9 recovery drills

The first scheduled set contained five inventory snapshots, 29 events, 102 measurements, zero acknowledgements and one Grafana dashboard. Both copies passed verification. Restarting MinIO preserved the original object checksum. PostgreSQL remained up and telemetry continued advancing.

| Backup and source | Isolated restore and checks | PostgreSQL age at start | Grafana age at start |
|---|---:|---:|---:|
| First, MinIO | 1.56 s | 15.19 s | 15.85 s |
| First, Mac | 1.47 s | 16.89 s | 17.55 s |
| Second, MinIO via browser | 1.56 s | 0.61 s | 1.31 s |

The measurements include archive retrieval, decryption, integrity checks, scratch database startup, restore, comparison and cleanup. They exclude VM provisioning and application cutover. A six-hour schedule targets roughly six hours of potential data loss under normal operation. The measured archive ages are point-in-time observations. Sleep, process downtime and failed backups can extend the gap.

The offline suite passed 19 tests with two pre-existing deprecation warnings. The cadence test uses simulated elapsed time. The initial scheduled run was observed live. The next six-hour run was not observed. Run `cd frontend && npm test -- --grep "backup permissions"` for the browser drill. It creates one real backup and tests the MinIO restore. The offline recover-files test uses synthetic data and never writes actual application data to a plaintext directory.

## Final integration run

Use the [first-run guide](SETUP.md#first-run) and wait for the recovery worker to verify its baseline. The browser suite expects historical events, including a degradation. On a fresh lab, run the evaluation before the full Playwright suite. Start the Grafana port forward, telemetry collector and backup service first.

```sh
bash scripts/check.sh
bash scripts/evaluate.sh
(cd frontend && npm test)
```

The evaluation deliberately interrupts demo service and changes its readiness path. It only targets the dedicated Kind lab. Do not run during another drill or a release. It saves benchmark samples and drill logs in a unique .local/results directory. The 55-second CPU task has its own timeout. The resource drill intentionally exits once, then fills a 12 MiB file on a memory-backed volume in a separate capped pod. It requires a measured memory reading and removes the test pod. The rollout drill retains a cleanup fallback if the worker fails. Check for the worker's rollback_applied event before attributing recovery to the worker.

The final campaign ran these steps individually, with the separate resource drill during HPA cooldown. The repeat script serializes those drills. Chrome tests write one inventory snapshot and one backup. The incident review browser test intercepts the write. The live recovery test uses isolated databases. See [results and scope](BENCHMARKS.md).
