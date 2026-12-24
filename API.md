# Local API

Use http://127.0.0.1:8000 on this Mac only. Machine-readable schema is at /openapi.json. The database setup generates separate random viewer and admin bearer tokens. Treat possession of a token as access to its role. There are no individual accounts, expiration or automatic rotation yet.

| Method and path | Access | Result |
|---|---|---|
| GET /health | Public | API process liveness only |
| GET /api/inventory | Viewer or admin | All cluster nodes and aegis-lab pods, deployments and services |
| POST /api/snapshots | Admin | 201 with new id, database timestamp and live inventory |
| GET /api/snapshots?limit=20 | Viewer or admin | Newest snapshots first, limit 1–100 |

Read current inventory from the project root without placing the token in the command arguments.

```sh
printf 'Authorization: Bearer %s\n' "$(cat .local/viewer.token)" | curl -fsS -H @- http://127.0.0.1:8000/api/inventory
```

Use the admin token file and POST to save a snapshot. No periodic collection is enabled. A service address does not establish HTTP availability. Running counts include regular containers only.

Missing or invalid tokens return 401. Insufficient privileges return 403. Invalid limits return 422. Unavailable dependencies return 503. The API invokes fixed read commands using the Kind administrator kubeconfig. Dedicated Kubernetes RBAC is pending Phase 6.

## Recovery and scaling history

`GET /api/events?limit=20` accepts viewer or admin tokens. Returns the newest 1–100 observations, each with id, observed_at, kind and details. Events include replica changes, degraded and recovered states, rollback decisions and measured drill results. Drills run locally from the command line only.
