# Local access and operational controls

AegisCloud is a single-user development lab. Keep its API and Grafana on loopback. The Kubernetes service accounts constrain normal application requests. All host processes still run as the same macOS user and share a filesystem. These permissions do not isolate processes from that user.

| Identity | Kubernetes permissions |
|---|---|
| aegis-inventory | List cluster nodes and lab pods, services and deployments |
| aegis-recovery | Read and patch the demo Deployment and read its HTTP service proxy |
| aegis-telemetry | Read the named demo and Prometheus service proxies |

The recovery account can patch the entire named Deployment. Application code restricts its automated change to the verified pod template. Administrative provisioning and opt-in drills use the original project kubeconfig. No runtime role needs pod exec or secret reads. The monitoring collectors retain their Phase 4 identities.

## Credentials and data

Generated files live under the ignored, owner-only .local directory. Service account tokens request eight hours and are written to owner-only kubeconfigs. Refreshing them does not invalidate previously issued tokens before expiry. The API viewer and admin bearer tokens remain local static credentials. Treat the Grafana password, database credentials and all kubeconfigs as private. Never commit or paste these files into tickets.

The lab namespace denies ingress and egress by default. Demo pods can contact each other on TCP 8080 and use CoreDNS. Kubernetes node traffic, including the service proxy in this Kind setup, is outside that pod isolation guarantee. Monitoring and system namespaces are outside this policy.

## Audit coverage

Denied API operations generate reason codes without request credentials. The report aggregates operational records stored in PostgreSQL. If storage fails, the API still rejects access and logs that auditing was unavailable. Database records are not immutable. The model only raises alerts. A statistical outlier never authorizes a rollback.

Image vulnerability scanning and infrastructure misconfiguration scanning are outside the implemented coverage.

## Backup boundary

The local backup worker uses the existing project administrator kubeconfig for a short-lived read-only volume helper and Docker for pg_dump and disposable restore targets. Treat host process access as privileged. MinIO credentials and the independent archive encryption key are generated in .local. The API never returns them. See [recovery material handling](RECOVERY.md#protect-the-recovery-material).
