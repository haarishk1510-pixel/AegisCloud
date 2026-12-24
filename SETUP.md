# Mac setup

Run from the project root in Terminal.

```sh
bash scripts/preflight.sh
```

This lists hardware and tool locations without installing anything. A missing executable means the shell cannot find it. Services intended to run in containers need no host executable. Python package versions in the inspection came from the active Miniconda environment. Use a project virtual environment for development.

## Phase 2 readiness

After provisioning, run `bash scripts/preflight.sh --ready`. This also checks for Docker, kubectl, Kind and Colima, contacts the dedicated Docker engine, queries the Kubernetes API readiness endpoint and waits for Ready nodes. A nonzero exit means the check failed. It does not provision anything.

Keep Docker Desktop stopped if already stopped. Use the explicit Docker context `colima-aegis`, private kubeconfig `.local/kubeconfig` and Kubernetes context `kind-aegis`. Never point a drill at the default context. A Docker client can be installed even when no engine is running. Colima supplies the Linux VM where the engine runs.

Do not commit local configuration, credentials, database dumps or Terraform state. Keep generated private files under .local with owner-only permissions.

## Run the local demo

With Docker CLI, kubectl, Colima and Kind installed, run from the repository root. The first run downloads images. The second script applies the demo manifest and checks DNS and HTTP inside the pod.

```sh
bash scripts/cluster.sh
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
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Use Ctrl+C in the server terminal to stop the API. Stop the database with `docker --context colima-aegis stop aegis-postgres`. Reuse the database script to start it again. PostgreSQL 17 stores data in volume aegis-pg17 inside Colima and publishes on 127.0.0.1 port 55432. Keep .local files private and intact. Losing the VM can destroy the volume. A volume is not a backup.

See [API access](API.md) and [testing](TESTING.md).
