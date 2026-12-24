# Technology choices

| Component | Why it is used | Local trade-off |
|---|---|---|
| Colima, Docker, Kind | One Linux VM runs the container engine and Kubernetes on ARM64. Kubernetes API behavior can be tested on a laptop. | All replicas depend on the same VM. |
| Terraform | Provides a plan and drift checks for durable namespaces and policies. | State belongs to this machine. The HPA owns replica count. |
| Kubernetes probes and HPA | Separate HTTP readiness, container restart and CPU scaling. | Resource utilization is relative to CPU requests. New pods take time to report samples. |
| FastAPI, psycopg and PostgreSQL | Provide typed HTTP routes and transactional event and measurement storage. | Inventory starts kubectl subprocesses per request. This adds latency. |
| React, TypeScript, Tailwind and Vite | Deliver a responsive console with same-origin API calls and locally bundled fonts. | The browser refreshes every 15 seconds, so short transitions can be missed. |
| Prometheus and Grafana | Scrape and chart resource counters and query scrape health. | Six-hour metrics retention limits long-term analysis. |
| Alloy and Loki | Collect selected pod logs and correlate them with a marked HTTP request. | A log-derived count can reset or replay. |
| scikit-learn | Combines an Isolation Forest with robust deviation thresholds. | Small baseline, no labeled production history. |
| MinIO and Fernet | Store authenticated encrypted archives using an S3 API and a second local copy. | The Mac holds the recovery key. No offsite copy. |
| Pytest, Playwright and GitHub Actions | Exercise application logic, Chrome workflows and isolated infrastructure delivery. | Live browser checks require the lab. Hosted execution has not been demonstrated. |

Version pins are in [Python dependencies](../requirements.lock), [npm dependencies](../frontend/package-lock.json), [the provider lock](../infra/terraform/.terraform.lock.hcl) and [tool installer](../scripts/tools.sh).
