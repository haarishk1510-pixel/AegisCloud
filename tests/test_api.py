import subprocess

import psycopg
import pytest
from fastapi.testclient import TestClient

from backend.main import app, cluster, storage

client = TestClient(app, base_url="http://localhost")


@pytest.fixture
def headers(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "LOCAL", tmp_path)
    for name in ("viewer", "admin"):
        (tmp_path / f"{name}.token").write_text(name)
    return {"Authorization": "Bearer viewer"}


def test_access(headers):
    assert client.get("/health").status_code == 200
    assert client.get("/api/inventory").status_code == 401
    assert client.get("/api/snapshots", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.post("/api/snapshots", headers=headers).status_code == 403
    assert client.get("/api/snapshots?limit=101", headers=headers).status_code == 422


@pytest.mark.parametrize("module,method,url,error", [
    (cluster, "inventory", "/api/inventory", subprocess.TimeoutExpired("private", 12)),
    (storage, "history", "/api/snapshots", psycopg.OperationalError("private")),
])
def test_outage(headers, monkeypatch, module, method, url, error):
    def fail(*args):
        raise error
    monkeypatch.setattr(module, method, fail)
    response = client.get(url, headers=headers)
    assert response.status_code == 503
    assert "private" not in response.text


def test_events(headers, monkeypatch):
    monkeypatch.setattr(storage, "events", lambda limit: [{"kind": "verified"}])
    assert client.get("/api/events").status_code == 401
    assert client.get("/api/events?limit=0", headers=headers).status_code == 422
    assert client.get("/api/events", headers=headers).json() == [{"kind": "verified"}]


def test_admin_report(headers, monkeypatch):
    audit = []
    monkeypatch.setattr(storage, "event", lambda kind, **kw: audit.append((kind, kw)))
    monkeypatch.setattr(storage, "audit_report", lambda: {"counts": []})
    assert client.get("/api/security/report", headers=headers).status_code == 403
    assert audit == [("access_denied", {"reason": "administrator_required"})]
    assert client.get("/api/security/report", headers={"Authorization": "Bearer admin"}).status_code == 200
    assert client.get("/api/anomalies/latest").status_code == 401
