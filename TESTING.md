# Backend verification

From the project root, run `.venv/bin/python -m pytest -q`. Tests use temporary credentials and simulated Kubernetes timeout and database failure conditions. No live cluster is needed.

With the demo, API and database running, execute `.venv/bin/python scripts/verify_api.py`. This checks authorization, compares four sets of resource names against kubectl, saves one real snapshot and retrieves it. Add `--restart-db` to briefly interrupt the dedicated database between writing and reading. Run only when the lab is idle.

Phase 3 verification passed all three pytest cases and the live restart check. Snapshot 1 matched after restart. FastAPI dependencies emitted deprecation warnings for OpenTelemetry logs and Starlette's httpx test client. The restart check does not test disaster recovery.

## Monitoring verification

With Grafana forwarded locally and the instrumented demo running, execute `.venv/bin/python scripts/verify_monitoring.py`. The script reads the provisioned dashboard through Grafana, sends a warmup and a uniquely marked request, checks four targets and six numeric panels, and searches Loki for that exact marker. Allow two minutes on a fresh deployment. The request counter appears after log traffic reaches Alloy.

The live check passed with a counter increase from 2 to 3, four targets up and matching marker 09a5bba068fb49cb8dce604a5f3fdd04. Demo working memory was 380928 bytes. This is a point sample, not a performance benchmark.
