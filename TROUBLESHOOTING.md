# Troubleshooting the local lab

Run commands from the repository root. Inspect the current state before changing a service. Keep the dedicated kubeconfig and Docker context explicit.

| Symptom | First check | Recovery |
|---|---|---|
| The console URL refuses connections | `curl -fsS http://127.0.0.1:8000/health` | Start the FastAPI command in [Setup](SETUP.md#first-run). If health works but the page is missing, rebuild the frontend and restart FastAPI. |
| The console signs in but inventory fails | `bash scripts/preflight.sh --ready` | Resume the VM with `bash scripts/cluster.sh`. Renew scoped credentials with `.venv/bin/python scripts/access.py` after eight hours. |
| Charts are empty | Inspect the telemetry terminal and the newest measurement time. | Run one collector, check Prometheus and wait for samples. The detector needs 16 previous observations. A measurement gap is not zero usage. |
| Grafana is unavailable | `curl -fsS http://127.0.0.1:3000/api/health` | Restart the loopback port forward in [Setup](SETUP.md#phase-4-monitoring). |
| Autoscaler shows unknown CPU | `kubectl --kubeconfig .local/kubeconfig --context kind-aegis -n aegis-lab top pods` | Allow new pods time to become ready and report samples. If the node address changed, rerun the scaling script. |
| Rollback did not start | Inspect observer output, the verified baseline and Deployment conditions. | The worker needs a previously verified template and an exceeded progress deadline. If restarted during a failure, review the desired image and redeploy it with `bash scripts/demo.sh`. |
| Backups show an offline scheduler | `.venv/bin/python -m backend.backups status` | Check PostgreSQL, Grafana, the VM and MinIO. Start one scheduler. For loss of the VM see [Recovery](RECOVERY.md). |
| Terraform proposes creating an existing namespace | Check the current directory and local Terraform state. | Stop before applying. Follow the [import procedure](DELIVERY.md#ownership-and-recovery). |
| The disposable delivery job finds an existing cluster | `docker --context colima-aegis ps` | Confirm who owns the existing job. Avoid starting concurrent delivery jobs. Never delete the permanent cluster to clear CI state. |

## Evidence to share

Include the step, tool versions, timestamp and redacted error. Omit tokens, kubeconfigs, Terraform state, backup keys and database contents. Opening a new browser session requires signing in again.
