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
