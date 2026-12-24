# Local backup and recovery

Open [AegisCloud](http://127.0.0.1:8000/) as an administrator and choose **Backups**. **Create backup** saves a new encrypted set. **Test restore** retrieves that set from MinIO, compares the restored data with the original snapshot and removes the disposable target. Neither button replaces the live application. Archive details include the ID for command-line use.

## Start or resume

Run these commands from the repository root after starting Colima, the application database, Kind and Grafana. Install dependencies and rebuild the frontend after upgrading from Phase 8.

```sh
.venv/bin/python -m pip install -r requirements.lock
(cd frontend && npm ci && npm run build)
bash scripts/minio.sh
.venv/bin/python -m backend.backups schedule
```

Start the API in another terminal as described in SETUP.md. Use one scheduler process. It checks every 30 seconds, creates an initial backup when none exists, and runs again six hours after the latest successful backup, including manual backups. Failed scheduled attempts retry after five minutes. Stop with Ctrl+C. Restart the scheduler after a reboot or if the process exits. There is no login agent or system-wide service.

The first MinIO start builds the pinned upstream source release inside the dedicated VM. The build downloads Go modules and needs additional disk and memory. The service binds the S3 endpoint to 127.0.0.1 port 59000. Its volume is aegis-minio-data. The private bucket is aegis-recovery. The browser console is disabled.

## Scope and consistency

- PostgreSQL 17 uses a read-only repeatable-read transaction and pg_dump with the same exported snapshot. Restoration compares sorted COPY data using row counts and SHA-256 across snapshots, measurements, acknowledgements and lab_events. The full database dump includes schema and sequences. Cluster roles and host configuration are separate.
- A short-lived Python helper mounts the Grafana claim read-only and uses SQLite online backup. Verification opens the database in memory, runs an integrity check and compares dashboard counts. The two databases have independent capture times.
- The encrypted set contains the dump, Grafana SQLite database and manifest. Fernet authenticated encryption is applied before storage. MinIO uploads are read back and checked against the local ciphertext. Catalog metadata, including counts and timestamps, stays on the Mac.
- Prometheus history, Loki logs, Alloy positions, Grafana plugin files, Kubernetes credentials, Terraform state and application secrets are outside this archive. Provisioning files belong in Git. The demo serves generated ephemeral content.

## Restore drills

Use the ID from the dashboard or the status command. Replace ARCHIVE_ID with the 32-character identifier. No credentials belong on the command line.

```sh
.venv/bin/python -m backend.backups status
.venv/bin/python -m backend.backups create
.venv/bin/python -m backend.backups verify ARCHIVE_ID
.venv/bin/python -m backend.backups host ARCHIVE_ID
```

The verify command uses MinIO. The host command reads the Mac copy without contacting MinIO. Both need Docker in the dedicated Colima context and the postgres:17-alpine image. Each creates an isolated container with networking disabled, a randomly generated password, no published ports and a 256 MiB temporary data filesystem. The database name is restore_lab. The application role is created without login. No application volume is mounted. The scratch container is stopped and removed after verification. This lab implementation keeps archives in memory. Reassess the memory and scratch storage limits as the database grows.

If the VM is lost, keep the Mac copy and key. To extract usable files without Docker or MinIO, run the following offline command.

```sh
.venv/bin/python -m backend.backups recover-files ARCHIVE_ID
```

This creates a fresh private directory under .local/backups with plaintext aegis.dump, grafana.db and manifest.json. Protect and remove the extracted files after use. Rebuild infrastructure separately, verify the archive in an isolated environment, and review restored data before any cutover. No automated cutover or live overwrite is implemented.

## Protect the recovery material

Keep .local/backup.key private and retain a separate secure copy of it and your encrypted archives on storage you control. Losing the key makes recovery impossible. Keep .local/minio.env for access to existing object storage. The Mac copy and Colima VM share the same physical machine and cannot protect against losing the Mac. Nothing has been sent off-device. Both backup locations retain all completed sets. Monitor available space. No automatic deletion is enabled.

If a scheduled job fails, confirm MinIO readiness, the existing project kubeconfig, the Grafana claim and database availability. Read the latest job status before retrying. A job lock prevents concurrent captures and restores. The dashboard shows a scheduler heartbeat and the most recent stored verification result. A past result does not establish present availability.
