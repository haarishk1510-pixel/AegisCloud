# Mac setup

Run from the project root in Terminal.

```sh
bash scripts/preflight.sh
```

This lists hardware and tool locations without installing anything. A missing executable means the shell cannot find it. Services intended to run in containers need no host executable. Python package versions in the inspection came from the active Miniconda environment. Use a project virtual environment for development.

## First run

Use an Apple Silicon Mac with hardware virtualization, Docker CLI and buildx, Colima, Kind, kubectl, Git, Python 3.13, npm and Node 24. The tested machine had 16 GiB RAM. Reserve 4 CPUs, 6 GiB RAM and a 24 GiB VM disk plus extra host space for downloads and builds. The first setup needs internet access to obtain public software. Chrome is needed only for browser tests. No AWS login or GitHub token is required.

1. Start with [Run the local demo](#run-the-local-demo). Review the Terraform plan, deploy the demo and close its optional port forward when finished.
2. Prepare the rest of the lab from the repository root. The MinIO build may take several minutes.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
(cd frontend && npm ci && npm run build)
bash scripts/database.sh
bash scripts/monitoring.sh
bash scripts/scaling.sh
.venv/bin/python scripts/access.py
bash scripts/minio.sh
```

3. Run each command below in a separate terminal from the repository root. Run only one instance of each process.

```sh
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
.venv/bin/python -m backend.telemetry
.venv/bin/python -m backend.recovery
.venv/bin/python -m backend.backups schedule
kubectl --kubeconfig .local/kubeconfig --context kind-aegis -n aegis-monitoring port-forward --address=127.0.0.1 svc/grafana 3000:3000
```

4. Run `pbcopy < .local/viewer.token` in another terminal. Open [AegisCloud](http://127.0.0.1:8000/), paste the token and clear the clipboard with `pbcopy < /dev/null`. Use the admin token for inventory capture and backup management. Wait at least four minutes for the initial anomaly baseline.
5. To pause, stop the host processes with Ctrl+C and run `colima stop aegis`. Restart with `bash scripts/cluster.sh`, refresh the monitoring, scaling and access configuration, then repeat step 3. Check `bash scripts/infra.sh drift` before a local release. Keep the project-local credentials and Terraform state.

The sections below describe individual components. Skip anything already running.

## Phase 2 readiness

After provisioning, run `bash scripts/preflight.sh --ready`. This also checks for Docker, kubectl, Kind and Colima, contacts the dedicated Docker engine, queries the Kubernetes API readiness endpoint and waits for Ready nodes. A nonzero exit means the check failed. It does not provision anything.

Keep Docker Desktop stopped if already stopped. Use the explicit Docker context `colima-aegis`, private kubeconfig `.local/kubeconfig` and Kubernetes context `kind-aegis`. Never point a drill at the default context. A Docker client can be installed even when no engine is running. Colima supplies the Linux VM where the engine runs.

Do not commit local configuration, credentials, database dumps or Terraform state. Keep generated private files under .local with owner-only permissions.

## Run the local demo

With Docker CLI, kubectl, Colima and Kind installed, run from the repository root. The first run downloads images. Review the saved Terraform plan before applying it. The demo script builds and loads the local workload image and checks DNS and HTTP.

```sh
bash scripts/cluster.sh
bash scripts/tools.sh
bash scripts/infra.sh plan
# Review the proposed namespaces and network policies before continuing.
bash scripts/infra.sh apply
bash scripts/demo.sh
kubectl --kubeconfig .local/kubeconfig --context kind-aegis -n aegis-lab port-forward service/demo 8080:80
```

Open http://127.0.0.1:8080 to see the plain text AegisCloud response. Press Ctrl+C to end forwarding. Run `colima stop aegis` to free VM memory without deleting the cluster. Repeat the startup commands to resume.

## Phase 3 backend

With the lab running and Python 3.13 installed, run from the project root.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
bash scripts/database.sh
.venv/bin/python scripts/access.py
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Use Ctrl+C in the server terminal to stop the API. Stop the database with `docker --context colima-aegis stop aegis-postgres`. Reuse the database script to start it again. PostgreSQL 17 stores data in volume aegis-pg17 inside Colima and publishes on 127.0.0.1 port 55432. Keep .local files private and intact. Losing the VM can destroy the volume. A volume is not a backup.

See [API access](API.md) and [testing](TESTING.md).

## Phase 4 monitoring

After starting the cluster and creating the Python environment, run these commands from the repository root. The first command updates the demo with a logged HTTP endpoint.

```sh
bash scripts/demo.sh
bash scripts/monitoring.sh
kubectl --kubeconfig .local/kubeconfig --context kind-aegis -n aegis-monitoring port-forward --address=127.0.0.1 svc/grafana 3000:3000
```

Keep the forwarding terminal open. Visit [AegisCloud in Grafana](http://127.0.0.1:3000/d/aegis). Sign in as **admin**. In another terminal use `pbcopy < .local/grafana-password` to copy the generated password, paste into Grafana and clear the clipboard with `pbcopy < /dev/null`. Keep the file private. It initializes a fresh Grafana database only. Changing it later does not reset an existing password.

Use Ctrl+C in the forwarding terminal to close browser access. The workloads continue collecting while the cluster runs. After a VM restart, rerun the monitoring script to refresh the kubelet address and public certificate, then restart forwarding. The four local-path claims survive pod recreation but deleting the cluster can erase their contents. A 1 GiB claim is a storage request, not an enforced filesystem quota.

## Phase 5 recovery and autoscaling

Start the cluster and database first. Run from the repository root with the Python environment installed. Reapply the scaling configuration after a cluster address or certificate change.

```sh
bash scripts/scaling.sh
.venv/bin/python -m backend.bootstrap
.venv/bin/python -m backend.recovery
```

Keep one observer running in its own terminal and wait for the verified event before deploying changes. Restart the API after upgrading its code. Stop the observer with Ctrl+C. Kubernetes probes and autoscaling continue without it. The observer needs PostgreSQL and the scoped aegis-recovery kubeconfig. It keeps the last verified pod template in memory. Restarting it during an outage loses that baseline. If no baseline exists, inspect deployment history and restore a reviewed revision manually.

The setup script fetches five checksum-pinned Kubernetes SIGs Metrics Server v0.8.1 manifests, uses the dedicated node's public certificate chain for kubelet verification and applies the demo and HPA. The upstream aggregated API registration skips server certificate verification on the API server to Metrics Server connection. Keep this setup confined to the local lab.

## Phase 6 access and anomaly collector

For an existing Phase 5 installation, update dependencies, initialize the new table and provision identities from the project root.

```sh
.venv/bin/python -m pip install -r requirements.lock
.venv/bin/python -m backend.bootstrap
.venv/bin/python scripts/access.py
```

Restart your API and recovery terminals after changing their code. With Prometheus and the demo ready, run one collector in a separate terminal.

```sh
.venv/bin/python -m backend.telemetry
```

Stop it with Ctrl+C. Allow about four minutes for 17 observations. Run `.venv/bin/python scripts/access.py` again before the eight-hour credentials expire or when restarting the cluster. Each new request or sample reads the refreshed files. The provisioning script needs the dedicated administrator kubeconfig. See [local controls](SECURITY.md).

## Phase 7 console

Open [AegisCloud](http://127.0.0.1:8000/) while the API is running. To install or rebuild, use Node 24 and the existing Python environment. Start the cluster, demo, database and monitoring first. Run from the repository root.

```sh
(cd frontend && npm ci && npm run build)
.venv/bin/python -m backend.bootstrap
.venv/bin/python scripts/access.py
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Start the API after the first build so it mounts frontend/dist. Run one telemetry collector and one recovery observer in separate terminals as described above. Restart older collectors after the database upgrade to populate the network chart. The Grafana link requires the Phase 4 port forward.

Copy a local token with `pbcopy < .local/viewer.token` or `pbcopy < .local/admin.token`, paste it into the sign-in form and clear the clipboard with `pbcopy < /dev/null`. Sign out from the sidebar. Only the theme preference persists across refreshes. These tokens are separate from the eight-hour Kubernetes credentials.

Select a measurement card to change the chart. Choose a time range and hover over the plot for readings. Select topology groups to see names and states. Click an event to expand details. Administrators can acknowledge selected incident types and capture inventory snapshots. Deployment and resource views are read-only. The Backups page verifies database recovery in isolated targets.

## Phase 9 backup service

Follow [backup startup and recovery](RECOVERY.md). Keep one scheduler running while the lab is active. Use the admin Backups page for recovery tests.
