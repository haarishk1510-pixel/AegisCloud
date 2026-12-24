"""Capture consistent source snapshots and verify them only in disposable targets."""
import hashlib
import os
import secrets
import sqlite3
import subprocess
import time
from datetime import datetime, timezone

from .storage import LOCAL, connect

DOCKER = ["docker", "--context", "colima-aegis"]
KUBE = ["kubectl", "--kubeconfig", str(LOCAL/"kubeconfig"), "--context", "kind-aegis",
        "-n", "aegis-monitoring"]
READER = LOCAL.parent/"infra/backup/reader.yaml"
SQLITE_COPY = """
import sqlite3, sys
src = sqlite3.connect("file:/source/grafana.db?mode=ro", uri=True)
dst = sqlite3.connect(":memory:")
src.backup(dst)
sys.stdout.buffer.write(dst.serialize())
"""


def now():
    return datetime.now(timezone.utc).isoformat()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(*args, **kwargs):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=100, **kwargs).stdout


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sqlite_check(data):
    with sqlite3.connect(":memory:") as db:
        db.deserialize(data)
        require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "SQLite integrity")
        return db.execute("SELECT count(*) FROM dashboard").fetchone()[0]


def grafana():
    pod = run(*KUBE, "create", "-f", READER, "-o", "name").decode().strip()
    try:
        run(*KUBE, "wait", "--for=condition=Ready", pod, "--timeout=80s")
        return run(*KUBE, "exec", pod, "--", "python", "-B", "-c", SQLITE_COPY)
    finally:
        run(*KUBE, "delete", pod, "--wait=false", "--ignore-not-found")


def copy_query(table):
    # Only known application tables are permitted in generated SQL.
    require(table in TABLES, "Unknown table")
    return f"COPY (SELECT * FROM public.{table} ORDER BY 1) TO STDOUT"


TABLES = ("snapshots", "lab_events", "measurements", "acknowledgements")


def fingerprint(data):
    return dict(rows=data.count(b"\n"), sha256=digest(data))


def postgres():
    with connect("postgres") as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        db.execute("SET LOCAL TIME ZONE 'UTC'")
        db.execute("SET LOCAL statement_timeout = '60s'")
        stamp = now()
        snapshot = db.execute("SELECT pg_export_snapshot() AS id").fetchone()["id"]
        tables = {}
        for table in TABLES:
            with db.cursor().copy(copy_query(table)) as stream:
                tables[table] = fingerprint(b"".join(stream))
        dump = run(*DOCKER, "exec", "aegis-postgres", "pg_dump", "-U", "postgres",
                   "-d", "aegis", "-Fc", "--snapshot", snapshot)
    require(dump.startswith(b"PGDMP"), "Invalid dump")
    return dump, stamp, tables


def restore_database(data, tables):
    require(set(tables) == set(TABLES), "Incomplete table inventory")
    image = run(*DOCKER, "image", "inspect", "postgres:17-alpine",
                "--format", "{{.Id}}").decode().strip()
    container = run(*DOCKER, "run", "--rm", "-d", "--network", "none",
                    "--name", "aegis-restore-"+secrets.token_hex(6),
                    "--memory", "512m", "--cpus", "0.75", "--tmpfs",
                    "/var/lib/postgresql/data:rw,size=256m", "-e", "POSTGRES_PASSWORD",
                    "-e", "POSTGRES_DB=restore_lab", image,
                    env={**os.environ, "POSTGRES_PASSWORD": secrets.token_hex(32)}).decode().strip()
    try:
        target = [*DOCKER, "exec", "-i", container]
        for _ in range(60):
            try:
                run(*target, "pg_isready", "-h", "127.0.0.1", "-U", "postgres", "-d", "restore_lab")
                break
            except subprocess.CalledProcessError:
                time.sleep(.5)
        else:
            raise TimeoutError("Scratch database unavailable")
        sql = [*target, "psql", "-Xq", "-v", "ON_ERROR_STOP=1", "-U", "postgres", "-d", "restore_lab"]
        run(*sql, "-c", "CREATE ROLE aegis_api NOLOGIN")
        run(*target, "pg_restore", "--exit-on-error", "--single-transaction", "-U",
            "postgres", "-d", "restore_lab", input=data)
        for name in TABLES:
            actual = run(*sql, "-c", "SET TIME ZONE 'UTC'", "-c", copy_query(name))
            require(fingerprint(actual) == tables[name], f"Mismatch in {name}")
    finally:
        run(*DOCKER, "stop", "-t", "5", container)
