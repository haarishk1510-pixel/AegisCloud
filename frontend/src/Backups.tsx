import { useEffect, useState } from "react";
import { Archive, ShieldCheck, Timer, DatabaseBackup } from "lucide-react";
import { api, type Session } from "./data";

type Result = {
  restore_seconds: number;
  postgres_age_seconds: number;
  grafana_age_seconds: number;
  verified_at: string;
};
type RecordItem = {
  id: string;
  completed: string;
  bytes: number;
  rows: Record<string, number>;
  dashboards: number;
  test?: Result;
  host_test?: Result;
  sha256: string;
};
type State = {
  backups: RecordItem[];
  job?: { state: string; action: string; error?: string };
  scheduled: boolean;
  interval_hours: number;
};
export function Backups({ session }: { session: Session }) {
  const [data, set] = useState<State>(),
    [busy, wait] = useState(""),
    [error, fail] = useState(""),
    [message, notify] = useState(""),
    [revision, refresh] = useState(0);
  useEffect(() => {
    if (session.role !== "admin") return;
    let active = true;
    async function read() {
      try {
        const next = await api(session.token, "backups");
        if (active) set(next);
      } catch (e) {
        if (active) fail((e as Error).message);
      }
    }
    read();
    const id = setInterval(read, 15000);
    return () => {
      active = false;
      clearInterval(id);
    };
  }, [session, revision]);
  if (session.role !== "admin")
    return (
      <section className="panel">
        <h2>Administrator access required</h2>
        <p>Only administrators can create and verify backups.</p>
      </section>
    );
  async function submit(id?: string) {
    wait(id ?? "create");
    fail("");
    notify("");
    try {
      const result = await api(
        session.token,
        id ? "backups/" + id + "/verify" : "backups",
        "POST",
      );
      notify(
        id
          ? "Restore verified in " +
              result.restore_seconds +
              " seconds. Scratch database removed."
          : "Encrypted backup saved and read back from MinIO.",
      );
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait("");
      refresh((i) => i + 1);
    }
  }
  const latest = data?.backups[0],
    disabled = !!busy || data?.job?.state === "running";
  return (
    <>
      <section className="panel stack">
        <div className="row">
          <h2 className="flex items-center gap-2">
            <DatabaseBackup className="blue" size={21} />
            Backup & recovery
          </h2>
          <button
            className="primary"
            disabled={disabled}
            onClick={() => submit()}
          >
            <Archive size={16} />
            {busy === "create" ? "Saving…" : "Create backup"}
          </button>
        </div>
        <p>
          PostgreSQL and Grafana · Encrypted copies in MinIO and on this Mac.
          Restore tests use disposable databases.
        </p>
        {data && (
          <div className="row">
            <span className={"badge " + (data.scheduled ? "good" : "bad")}>
              {data.scheduled
                ? "Every " + data.interval_hours + " hours"
                : "Scheduler offline"}
            </span>
            <small>
              Last successful backup ·{" "}
              {latest ? new Date(latest.completed).toLocaleString() : "None"}
            </small>
          </div>
        )}
        {data?.job?.state === "failed" && (
          <p className="warning">Last operation failed · {data.job.error}</p>
        )}
        {message && <p role="status">{message}</p>}
        {error && <p role="alert">{error}</p>}
      </section>
      {data?.backups.map((row) => (
        <section key={row.id} className="panel">
          <div className="row">
            <h2>{new Date(row.completed).toLocaleString()}</h2>
            <button
              className="link"
              disabled={disabled}
              onClick={() => submit(row.id)}
            >
              <ShieldCheck size={16} />
              {busy === row.id ? "Restoring…" : "Test restore"}
            </button>
          </div>
          <p className="my-3">
            {(row.bytes / 1024).toFixed(1)} KiB ·{" "}
            {Object.values(row.rows).reduce((a, b) => a + b, 0)} rows ·{" "}
            {row.dashboards} Grafana dashboard{row.dashboards === 1 ? "" : "s"}
          </p>
          {row.test ? (
            <div className="line">
              <span className="badge good">MinIO restore verified</span>
              <span className="flex gap-2 items-center">
                <Timer size={16} />
                {row.test.restore_seconds}s restore
              </span>
              <small>
                PostgreSQL age at test · {row.test.postgres_age_seconds}s
              </small>
            </div>
          ) : (
            <small>No MinIO restore test recorded</small>
          )}
          <details>
            <summary>Archive details</summary>
            <pre>
              {JSON.stringify(
                {
                  id: row.id,
                  sha256: row.sha256,
                  rows: row.rows,
                  minio: row.test,
                  mac: row.host_test,
                },
                null,
                2,
              )}
            </pre>
          </details>
        </section>
      ))}
    </>
  );
}
