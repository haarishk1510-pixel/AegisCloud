# AegisCloud portfolio walkthrough

**Repository description**
A local Kubernetes lab for observing workloads, testing recovery, autoscaling under load and verifying encrypted backups on Apple Silicon.

**Suggested topics**
`kubernetes` `kind` `terraform` `fastapi` `react` `prometheus` `grafana` `sre` `disaster-recovery` `apple-silicon`

## Five-minute walkthrough

Prepare the lab using the [first-run instructions](../SETUP.md#first-run). Let the detector warm up and confirm the recovery observer has verified the demo. The rollout exercise changes only the isolated demo. Avoid concurrent deployments.

1. **Trace a request.** Show the console overview and the [architecture diagram](../ARCHITECTURE.md). Explain why the API reads inventory through Kubernetes while the collector stores time-series samples in PostgreSQL. Open the Grafana link.
2. **Explain the scaling evidence.** Show the [captured three-pod overview](images/desktop.png) and [measurements](../BENCHMARKS.md). The HPA acts on CPU requests. The anomaly detector records a signal independently.
3. **Demonstrate a failed release.** With the observer running, execute `.venv/bin/python -m backend.drills rollout`. Watch Deployments and Incidents. The invalid readiness path stops the new pod becoming ready. The worker restores the verified template after the deadline and checks HTTP again.
4. **Prove the backup is usable.** Sign in as admin and open Backups. Select **Test restore** on a completed set. Explain the difference between its age at test time and the time needed to restore it.
5. **Name the limits.** All replicas share a host. Losing the Mac can destroy both copies. The next engineering priorities are independent storage, a persistent rollback baseline and a hosted pipeline run.

## Résumé examples

- Built a React and FastAPI console for a local Kind cluster with Terraform-managed namespaces, role-based access and Prometheus, Grafana and Loki observability.
- Automated failed rollout recovery and measured horizontal scaling from one to three ready replicas in 30.5 seconds under a bounded CPU load.
- Verified encrypted PostgreSQL and Grafana backups using disposable databases, row checksums and SQLite integrity checks.

## Publication checklist

- Use the repository root as the project root. Set the repository description and topics above if useful.
- Review the tracked files, screenshots and commit author information before publication. Keep .local, credentials, state files and archives private.
- Choose a license before inviting redistribution. No project license has been selected on the owner's behalf.
- The [workflow](../.github/workflows/verify.yml) runs its hosted job only for public repositories. Add a CI badge only after a remote workflow succeeds.
- Use relative links to the screenshots when presenting online. The loopback console links work only on a computer running the lab.

[Mobile screenshot](images/phone.png) · [Testing guide](../TESTING.md) · [Recovery guide](../RECOVERY.md)
