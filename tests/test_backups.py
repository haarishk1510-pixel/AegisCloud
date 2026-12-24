import fcntl
import sqlite3

import pytest
from cryptography.fernet import Fernet, InvalidToken

from backend import backups as b
from backend.archives import TABLES, fingerprint
from fastapi.testclient import TestClient
from backend.main import app
from backend import storage


@pytest.fixture
def local(tmp_path, monkeypatch):
    monkeypatch.setattr(b, "ROOT", tmp_path)
    monkeypatch.setattr(b, "KEY", tmp_path/"backup.key")
    monkeypatch.setattr(storage, "LOCAL", tmp_path)
    for name in ("viewer", "admin"):
        (tmp_path/(name+".token")).write_text(name)
    return tmp_path


def test_api_permissions(local, monkeypatch):
    client = TestClient(app, base_url="http://localhost")
    viewer = {"Authorization": "Bearer viewer"}
    admin = {"Authorization": "Bearer admin"}
    assert client.get("/api/backups").status_code == 401
    assert client.get("/api/backups", headers=viewer).status_code == 403
    assert client.post("/api/backups", headers=viewer).status_code == 403
    assert client.get("/api/backups", headers=admin).json()["backups"] == []
    url = "/api/backups/"+"a"*32+"/verify"
    assert client.post(url, headers=viewer).status_code == 403
    assert client.post(url, headers=admin).status_code == 404
    assert client.post("/api/backups/bad/verify", headers=admin).status_code == 422


def test_lock_and_interrupted_job(local):
    b.save(local/"job", {"state": "running"})
    with (local/"lock").open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        assert b.status()["job"]["state"] == "running"
        with pytest.raises(BlockingIOError):
            b.job("create")
    assert b.status()["job"]["error"] == "Interrupted"


def test_six_hour_cadence(monkeypatch):
    assert b.due([])
    monkeypatch.setattr(b, "age", lambda stamp: int(stamp))
    assert not b.due([{"completed": "21599"}])
    assert b.due([{"completed": "21600"}])


def test_local_recovery_and_integrity(local, monkeypatch):
    objects = {}

    class Bucket:
        def bucket_exists(self, name):
            return True

        def list_objects(self, name):
            return iter(objects)

        def put_object(self, bucket, key, stream, length):
            objects[key] = stream.read()

    monkeypatch.setattr(b, "store", Bucket)
    monkeypatch.setattr(b, "fetch", lambda client, name: objects[name])
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE dashboard(id INT)")
        sqlite = db.serialize()
    monkeypatch.setattr(b, "grafana", lambda: sqlite)
    tables = {key: fingerprint(b"") for key in TABLES}
    monkeypatch.setattr(b, "postgres", lambda: (b"synthetic", b.now(), tables))
    code = b.job("create")["id"]
    data = objects[code+".enc"]
    assert b"synthetic" not in data
    assert b.recover_files(code) != b.recover_files(code)
    for directory in local.glob("recovered-*"):
        assert (directory/"aegis.dump").read_bytes() == b"synthetic"
        assert (directory/"grafana.db").read_bytes() == sqlite
    with pytest.raises(InvalidToken):
        b.unpack(Fernet(b.KEY.read_bytes()), data[:-10], code)
    with pytest.raises(ValueError):
        b.unpack(Fernet(b.KEY.read_bytes()), data, "b"*32)
    b.KEY.unlink()
    with pytest.raises(ValueError):
        b.job("create")
    assert b.status()["job"]["state"] == "failed"
