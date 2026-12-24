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

Use the admin token file and POST to save a snapshot. Inventory snapshots are on demand. The separate telemetry worker samples resource usage periodically. A service address does not establish HTTP availability. Running counts include regular containers only.

Missing or invalid tokens return 401. Insufficient privileges return 403. Invalid limits return 422. Unavailable dependencies return 503. The API uses a scoped inventory identity. See SECURITY.md for role boundaries.

## Recovery and scaling history

`GET /api/events?limit=20` accepts viewer or admin tokens. Returns the newest 1–100 observations, each with id, observed_at, kind and details. Events include replica changes, degraded and recovered states, rollback decisions and measured drill results. Drills run locally from the command line only.

## Telemetry and access history

- Viewer and admin can read `GET /api/anomalies/latest`. The state is stale after a minute without measurements, warming_up until 16 prior samples exist, or scored. Scored results include a timestamp, raw measurements, severity, signal names, model score, deviations and nearby events.
- Only admin can read `GET /api/security/report`. It summarizes access denials, anomalies, manual reviews and rollback actions over the last 24 hours with at most 50 recent records. This is operational event history. A viewer still has access to the general event feed.

## Administration console

- GET /api/session returns the current bearer role.
- GET /api/measurements returns up to 250 time-ordered observations from the preceding hour. CPU is in cores, memory in bytes, proxy latency in milliseconds and network rates in bytes per second. The UI adds received and transmitted traffic and displays KiB/s. Missing measurements are gaps.
- POST /api/events/{event_id}/acknowledge requires admin access. An anomaly, degradation, deadline expiry or manual review can be acknowledged once. Repeating the request returns the original review timestamp. It never marks a service recovered.
- GET /api/events includes reviewed_at. The console requests the latest 100 events and snapshots.

## Backup administration

All three routes require the admin role. The viewer receives 403.

- GET /api/backups returns the latest 50 completed sets, their verification records, the latest job state and scheduler heartbeat status.
- POST /api/backups creates and reads back a new encrypted set, returning 201 on success.
- POST /api/backups/{code}/verify tests an existing MinIO set in disposable databases. The ID is 32 lowercase hexadecimal characters.

Commands run synchronously. A conflicting operation returns 409. Missing archives in the local catalog return 404 on verification. Operational failures return 503 without exposing credentials. No route accepts a destination, executes an in-place restore or returns decrypted data.
