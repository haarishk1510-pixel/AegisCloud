"""Initialize the local database and issue owner-only API credentials."""
import secrets

from psycopg import sql

from .storage import LOCAL, connect


def credential(name):
    path = LOCAL / name
    if not path.exists():
        with path.open("x") as file:
            path.chmod(0o600)
            file.write(secrets.token_hex(32))
    return path.read_text().strip()


def main():
    with connect("postgres") as db:
        password = credential("db-password")
        if not db.execute("SELECT 1 FROM pg_roles WHERE rolname='aegis_api'").fetchone():
            db.execute(sql.SQL("CREATE ROLE aegis_api LOGIN PASSWORD {}").format(
                sql.Literal(password)))
        db.execute("""
            CREATE TABLE IF NOT EXISTS snapshots (
                id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                captured_at timestamptz NOT NULL DEFAULT now(),
                inventory jsonb NOT NULL
            );
            GRANT SELECT, INSERT ON snapshots TO aegis_api;
            CREATE TABLE IF NOT EXISTS lab_events (
                id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                observed_at timestamptz NOT NULL DEFAULT now(),
                kind text NOT NULL, details jsonb NOT NULL
            );
            GRANT SELECT, INSERT ON lab_events TO aegis_api;
            CREATE TABLE IF NOT EXISTS acknowledgements (
                event_id bigint PRIMARY KEY REFERENCES lab_events(id),
                reviewed_at timestamptz NOT NULL DEFAULT now()
            );
            GRANT SELECT, INSERT ON acknowledgements TO aegis_api;
            CREATE TABLE IF NOT EXISTS measurements (
                id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                sampled_at timestamptz NOT NULL DEFAULT now(),
                cpu_cores double precision NOT NULL, memory_bytes double precision NOT NULL,
                latency_ms double precision NOT NULL
            );
            ALTER TABLE measurements ADD COLUMN IF NOT EXISTS rx_bps double precision;
            ALTER TABLE measurements ADD COLUMN IF NOT EXISTS tx_bps double precision;
            GRANT SELECT, INSERT ON measurements TO aegis_api;
        """)
    with connect() as db:
        db.execute("SELECT id FROM snapshots LIMIT 1")
    for role in ("admin", "viewer"):
        credential(role + ".token")
    print("Database ready")


if __name__ == "__main__":
    main()
