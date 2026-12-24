# Backend verification

From the project root, run `.venv/bin/python -m pytest -q`. Tests use temporary credentials and simulated Kubernetes timeout and database failure conditions. No live cluster is needed.

With the demo, API and database running, execute `.venv/bin/python scripts/verify_api.py`. This checks authorization, compares four sets of resource names against kubectl, saves one real snapshot and retrieves it. Add `--restart-db` to briefly interrupt the dedicated database between writing and reading. Run only when the lab is idle.

Phase 3 verification passed all three pytest cases and the live restart check. Snapshot 1 matched after restart. FastAPI dependencies emitted deprecation warnings for OpenTelemetry logs and Starlette's httpx test client. The restart check does not test disaster recovery.
