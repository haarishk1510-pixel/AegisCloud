import json
import logging
import secrets
import subprocess

import psycopg
from fastapi import Path, Depends, FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import backups, cluster, storage

app = FastAPI(title="AegisCloud", version="0.1.0", docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
bearer = HTTPBearer(auto_error=False)


def denied(reason):
    try:
        storage.event("access_denied", reason=reason)
    except (OSError, psycopg.Error):
        logging.getLogger("uvicorn.error").warning(json.dumps({"event": "audit_unavailable"}))


def role(auth=Depends(bearer)):
    if auth:
        for name in ("viewer", "admin"):
            token = (storage.LOCAL / f"{name}.token").read_bytes().strip()
            if token and secrets.compare_digest(auth.credentials.encode(), token):
                return name
    denied("authentication_required")
    raise HTTPException(401, "Bearer token required", headers={"WWW-Authenticate": "Bearer"})


async def unavailable(request, error):
    logging.getLogger("uvicorn.error").warning(json.dumps({
        "event": "dependency_unavailable", "path": request.url.path,
        "error": type(error).__name__}))
    return JSONResponse({"detail": "Local dependency unavailable"}, status_code=503)


for failure in (psycopg.Error, subprocess.SubprocessError, OSError, json.JSONDecodeError):
    app.add_exception_handler(failure, unavailable)


@app.get("/health")
def health():
    """Process liveness only."""
    return {"status": "ok"}


@app.get("/api/inventory")
def live(user=Depends(role)):
    return cluster.inventory()


@app.post("/api/snapshots", status_code=201)
def capture(user=Depends(role)):
    if user != "admin":
        denied("administrator_required")
        raise HTTPException(403, "Administrator required")
    return storage.record(cluster.inventory())


@app.get("/api/snapshots")
def snapshots(limit: int = Query(20, ge=1, le=100), user=Depends(role)):
    return storage.history(limit)


@app.get("/api/events")
def events(limit: int = Query(20, ge=1, le=100), user=Depends(role)):
    """Recent recovery incidents, verification results and replica changes."""
    return storage.events(limit)


@app.get("/api/anomalies/latest")
def anomalies(user=Depends(role)):
    from .detection import latest
    return latest()


@app.get("/api/security/report")
def security_report(user=Depends(role)):
    if user != "admin":
        denied("administrator_required")
        raise HTTPException(403, "Administrator required")
    return storage.audit_report()


@app.get("/api/session")
def session(user=Depends(role)):
    return {"role": user}


@app.get("/api/measurements")
def measurements(user=Depends(role)):
    return storage.measurements()




@app.post("/api/events/{event_id}/acknowledge")
def acknowledge(event_id: int, user=Depends(role)):
    if user != "admin":
        denied("administrator_required")
        raise HTTPException(403, "Administrator required")
    result = storage.acknowledge(event_id)
    if not result:
        raise HTTPException(404, "No reviewable event")
    return result


def administrator(user=Depends(role)):
    if user != "admin":
        denied("administrator_required")
        raise HTTPException(403, "Administrator required")


def run_backup(action, code=None):
    try:
        return backups.job(action, code)
    except BlockingIOError:
        raise HTTPException(409, "Another backup operation is running") from None
    except Exception as exc:
        logging.getLogger("uvicorn.error").error("Backup job failed: %s", type(exc).__name__)
        raise HTTPException(503, "Backup operation failed") from None


@app.get("/api/backups", dependencies=[Depends(administrator)])
def backup_history():
    return backups.status()


@app.post("/api/backups", status_code=201, dependencies=[Depends(administrator)])
def create_backup():
    return run_backup("create")


@app.post("/api/backups/{code}/verify", dependencies=[Depends(administrator)])
def verify_backup(code: str = Path(pattern="^[0-9a-f]{32}$")):
    if not (backups.ROOT / (code + ".json")).is_file():
        raise HTTPException(404, "Unknown backup")
    return run_backup("verify", code)


dist = storage.LOCAL.parent / "frontend" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="console")
