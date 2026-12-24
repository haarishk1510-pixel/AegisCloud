"""Encrypted backup sets with a host copy, MinIO mirror and isolated verification."""
import argparse
import fcntl
import io
import json
import os
import tempfile
import re
import time
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import urllib3
from cryptography.fernet import Fernet
from minio import Minio

from .archives import digest, grafana, now, postgres, require, restore_database, sqlite_check
from .storage import LOCAL

ROOT = LOCAL / "backups"
BUCKET = "aegis-recovery"
KEY = LOCAL / "backup.key"
INTERVAL = 6 * 3600


def store():
    values = dict(line.split("=", 1) for line in (LOCAL/"minio.env").read_text().splitlines())
    return Minio("127.0.0.1:59000", access_key=values["MINIO_ROOT_USER"],
                 secret_key=values["MINIO_ROOT_PASSWORD"], secure=False,
                 http_client=urllib3.PoolManager(timeout=urllib3.Timeout(connect=3, read=30),
                                                retries=False))


def write(path, data):
    temp = path.with_suffix(".tmp-"+uuid.uuid4().hex)
    with temp.open("xb") as file:
        temp.chmod(0o600)
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    temp.replace(path)


def save(path, record):
    write(path, json.dumps(record).encode())


def age(stamp):
    return round((datetime.now(timezone.utc)-datetime.fromisoformat(stamp)).total_seconds(), 2)


def fetch(client, name):
    response = client.get_object(BUCKET, name)
    try:
        return response.read()
    finally:
        response.close()
        response.release_conn()


def create():
    client = store()
    if not client.bucket_exists(BUCKET):
        client.make_bucket(BUCKET)
    if not KEY.exists():
        require(not any(ROOT.glob("*.enc")) and not next(client.list_objects(BUCKET), None),
                "Backup key missing for existing archives")
        write(KEY, Fernet.generate_key())
    cipher = Fernet(KEY.read_bytes())
    code = uuid.uuid4().hex
    name = code+".enc"
    started = time.monotonic()
    grafana_start = now()
    sqlite = grafana()
    dashboards = sqlite_check(sqlite)
    dump, stamp, tables = postgres()
    manifest = dict(id=code, postgres_at=stamp, grafana_at=grafana_start, tables=tables,
                    dashboards=dashboards, postgres_sha256=digest(dump), grafana_sha256=digest(sqlite))
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr("aegis.dump", dump)
        bundle.writestr("grafana.db", sqlite)
        bundle.writestr("manifest.json", json.dumps(manifest))
    payload = cipher.encrypt(archive.getvalue())
    write(ROOT/name, payload)
    client.put_object(BUCKET, name, io.BytesIO(payload), len(payload))
    require(digest(fetch(client, name)) == digest(payload), "Object readback mismatch")
    record = dict(id=code, postgres_at=stamp, grafana_at=grafana_start, completed=now(),
                  bytes=len(payload), sha256=digest(payload), seconds=round(time.monotonic()-started, 2),
                  rows={key: value["rows"] for key, value in tables.items()}, dashboards=dashboards)
    save(ROOT/(code+".json"), record)
    return record


def unpack(cipher, payload, code):
    with zipfile.ZipFile(io.BytesIO(cipher.decrypt(payload))) as bundle:
        meta = json.loads(bundle.read("manifest.json"))
        dump = bundle.read("aegis.dump")
        sqlite = bundle.read("grafana.db")
    require(meta["id"] == code and digest(dump) == meta["postgres_sha256"]
            and digest(sqlite) == meta["grafana_sha256"], "Archive mismatch")
    return meta, dump, sqlite


def recover_files(code):
    """Offline Mac recovery. Write only to a newly allocated private directory."""
    require(re.fullmatch("[0-9a-f]{32}", code), "Invalid ID")
    payload = (ROOT/(code+".enc")).read_bytes()
    meta, dump, sqlite = unpack(Fernet(KEY.read_bytes()), payload, code)
    require(sqlite_check(sqlite) == meta["dashboards"], "Dashboard count mismatch")
    directory = Path(tempfile.mkdtemp(prefix="recovered-", dir=ROOT))
    write(directory/"grafana.db", sqlite)
    write(directory/"aegis.dump", dump)
    save(directory/"manifest.json", meta)
    return {"directory": str(directory)}


def verify(code, host=False):
    require(re.fullmatch("[0-9a-f]{32}", code), "Invalid ID")
    started = time.monotonic()
    stamp = now()
    name = code+".enc"
    payload = (ROOT/name).read_bytes() if host else fetch(store(), name)
    meta, dump, sqlite = unpack(Fernet(KEY.read_bytes()), payload, code)
    require(sqlite_check(sqlite) == meta["dashboards"], "Dashboard count mismatch")
    restore_database(dump, meta["tables"])
    def gap(point):
        return round((datetime.fromisoformat(stamp)-datetime.fromisoformat(point)).total_seconds(), 2)
    result = dict(id=code, verified_at=now(), source="Mac" if host else "MinIO",
                  restore_seconds=round(time.monotonic()-started, 2),
                  postgres_age_seconds=gap(meta["postgres_at"]),
                  grafana_age_seconds=gap(meta["grafana_at"]))
    save(ROOT/(code+(".host" if host else ".verified")), result)
    return result


def catalog():
    records = [json.loads(p.read_text()) for p in ROOT.glob("?"*32+".json")]
    return sorted(records, key=lambda r: r["completed"], reverse=True)


def status():
    def read(name):
        path = ROOT/name
        return json.loads(path.read_text()) if path.is_file() else None
    records = catalog()[:50]
    for r in records:
        r["test"] = read(r["id"]+".verified")
        r["host_test"] = read(r["id"]+".host")
    beat = read("heartbeat")
    active = bool(beat and age(beat["time"]) < 90)
    last = read("job")
    if last and last["state"] == "running":
        with (ROOT/"lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                pass
            else:
                last = read("job")
                if last["state"] == "running":
                    last.update(state="failed", error="Interrupted")
    return dict(backups=records, job=last, scheduled=active, interval_hours=INTERVAL//3600)


def job(action, code=None):
    ROOT.mkdir(mode=0o700, exist_ok=True)
    with (ROOT/"lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = dict(action=action, started=now(), state="running", id=code)
        save(ROOT/"job", state)
        try:
            result = create() if action == "create" else verify(code, action == "host")
        except Exception as error:
            save(ROOT/"job", dict(state, state="failed", error=type(error).__name__))
            raise
        save(ROOT/"job", dict(state, state="complete", id=result["id"], completed=now()))
        return result


def due(records):
    return not records or age(records[0]["completed"]) >= INTERVAL


def schedule():
    retry = 0
    while True:
        save(ROOT/"heartbeat", {"time": now()})
        records = catalog()
        if time.monotonic() >= retry and due(records):
            try:
                print(json.dumps(job("create")), flush=True)
            except Exception as error:
                print("Backup deferred", type(error).__name__, flush=True)
                retry = time.monotonic()+300
        time.sleep(30)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["create", "verify", "host", "status", "schedule", "recover-files"])
    parser.add_argument("id", nargs="?")
    args = parser.parse_args()
    ROOT.mkdir(mode=0o700, exist_ok=True)
    if args.action == "schedule":
        schedule()
    elif args.action == "status":
        print(json.dumps(status(), indent=2))
    else:
        if args.action != "create" and not args.id:
            parser.error("Specify an archive ID")
        print(json.dumps(recover_files(args.id) if args.action == "recover-files" else job(args.action, args.id)))
