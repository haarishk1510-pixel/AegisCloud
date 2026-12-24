from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

LOCAL = Path(__file__).resolve().parents[1] / ".local"


def connect(user="aegis_api"):
    filename = "postgres.env" if user == "postgres" else "db-password"
    password = (LOCAL / filename).read_text().strip().split("=", 1)[-1]
    return psycopg.connect(host="127.0.0.1", port=55432, dbname="aegis",
                           user=user, password=password, connect_timeout=3,
                           options="-c statement_timeout=5000", row_factory=dict_row)


def record(inventory):
    with connect() as db:
        return db.execute(
            "INSERT INTO snapshots (inventory) VALUES (%s) RETURNING *",
            (Jsonb(inventory),)
        ).fetchone()


def history(limit):
    with connect() as db:
        return db.execute(
            "SELECT * FROM snapshots ORDER BY id DESC LIMIT %s", (limit,)
        ).fetchall()


def event(kind, **details):
    with connect() as db:
        db.execute("INSERT INTO lab_events(kind, details) VALUES (%s, %s)",
                   (kind, Jsonb(details)))


def events(limit):
    with connect() as db:
        return db.execute("SELECT * FROM lab_events ORDER BY id DESC LIMIT %s",
                          (limit,)).fetchall()


def audit_report():
    with connect() as db:
        counts = db.execute("""
            SELECT kind,count(*) AS total, max(observed_at) AS latest FROM lab_events
            WHERE observed_at > now()-interval '24 hours'
              AND kind IN ('access_denied','anomaly','manual_review','rollback_applied')
            GROUP BY kind ORDER BY kind
        """).fetchall()
        recent = db.execute("""
            SELECT id,observed_at,kind,details FROM lab_events
            WHERE observed_at > now()-interval '24 hours'
              AND kind IN ('access_denied','anomaly','manual_review','rollback_applied')
            ORDER BY id DESC LIMIT 50
        """).fetchall()
    return dict(hours=24, counts=counts, recent=recent)
