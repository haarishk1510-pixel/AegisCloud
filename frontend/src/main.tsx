import { useState, useEffect, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
import {
  Cloud,
  LayoutDashboard,
  Boxes,
  Rocket,
  ShieldCheck,
  TriangleAlert,
  Terminal,
  DatabaseBackup,
  Camera,
  Sun,
  Moon,
  LogOut,
  RefreshCw,
  Menu,
  X,
  ChevronRight,
  Activity,
  Layers,
  ArrowRight,
  ArrowUpRight,
  LockKeyhole,
  KeyRound,
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import "./style.css";
import {
  api,
  load,
  clock,
  human,
  type Data,
  type Session,
  type Entry,
  type Inventory,
} from "./data";
import { Backups } from "./Backups";
import { Metrics } from "./Charts";
const pages = [
  "Overview",
  "Resources",
  "Deployments",
  "Incidents",
  "Security",
  "Snapshots",
  "Event logs",
  "Backups",
];
const icons = [
  LayoutDashboard,
  Boxes,
  Rocket,
  TriangleAlert,
  ShieldCheck,
  Camera,
  Terminal,
  DatabaseBackup,
];
function Brand() {
  return (
    <div className="brand">
      <i>
        <Cloud size={24} strokeWidth={2.5} />
      </i>
      AegisCloud
    </div>
  );
}
function Login({ enter }: { enter: (s: Session) => void }) {
  const [error, set] = useState(""),
    [busy, wait] = useState(false);
  async function login(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const token = String(new FormData(e.currentTarget).get("token")).trim();
    wait(true);
    try {
      const { role } = await api(token, "session");
      enter({ token, role });
    } catch (e) {
      set((e as Error).message);
    } finally {
      wait(false);
    }
  }
  return (
    <main className="login">
      <div className="pitch">
        <Brand />
        <div>
          <div className="orbit">
            <Layers size={64} />
            <i>
              <Boxes />
            </i>
            <i>
              <ShieldCheck />
            </i>
            <i>
              <Activity />
            </i>
          </div>
          <h1>
            Local infrastructure
            <br />
            console
          </h1>
          <p>Kubernetes · Observability · Recovery</p>
        </div>
        <small>AEGIS / CONTROL PLANE</small>
      </div>
      <form onSubmit={login}>
        <Brand />
        <KeyRound size={28} />
        <h1>Sign in to AegisCloud</h1>
        <p>Use your local viewer or administrator token.</p>
        <label>
          Access token
          <input
            name="token"
            type="password"
            required
            autoComplete="off"
            placeholder="Paste your access token"
          />
        </label>
        {error && <p role="alert">{error}</p>}
        <button className="primary" disabled={busy}>
          {busy ? "Connecting…" : "Sign in"}
          <ArrowRight size={16} />
        </button>
        <details>
          <summary>Where is my token?</summary>In the project directory, run{" "}
          <code>pbcopy &lt; .local/viewer.token</code> or use{" "}
          <code>.local/admin.token</code> for administrator access. Paste above
          and clear your clipboard.
        </details>
        <small className="flex gap-2 items-center">
          <LockKeyhole size={14} />
          Your session ends on refresh or sign out.
        </small>
      </form>
    </main>
  );
}
function Badge({ ok, text }: { ok: boolean; text: string }) {
  return <span className={"badge " + (ok ? "good" : "bad")}>{text}</span>;
}
function Feed({
  items,
  logs = false,
  review,
}: {
  items: Entry[];
  logs?: boolean;
  review?: (id: number) => void;
}) {
  return (
    <div className={logs ? "logs" : "feed"}>
      {!items.length && <p className="empty">No matching events</p>}
      {items.map((e) => (
        <details key={e.id}>
          <summary>
            {!logs &&
              ([
                "access_denied",
                "degraded",
                "anomaly",
                "manual_review",
                "deadline_exceeded",
              ].includes(e.kind) ? (
                <TriangleAlert className="amber" />
              ) : (
                <Activity className="blue" />
              ))}
            <b>{human(e.kind)}</b>
            <small>
              {new Date(e.observed_at).toLocaleDateString(undefined, {
                month: "short",
                day: "numeric",
              })}{" "}
              · {clock(e.observed_at)}
            </small>
            <ChevronRight size={14} />
          </summary>
          <pre>{JSON.stringify(e.details, null, 2)}</pre>
          {e.reviewed_at ? (
            <p>Reviewed {new Date(e.reviewed_at).toLocaleString()}</p>
          ) : (
            review &&
            [
              "degraded",
              "anomaly",
              "manual_review",
              "deadline_exceeded",
            ].includes(e.kind) && (
              <button className="primary my-2" onClick={() => review(e.id)}>
                Acknowledge event #{e.id}
              </button>
            )
          )}
        </details>
      ))}
    </div>
  );
}
function Resources({ inv }: { inv: Inventory }) {
  return (
    <div className="stack">
      {[
        [
          "Nodes",
          inv.nodes.map((x) => [
            x.name,
            x.ready === "True" ? "Ready" : "Not ready",
          ]),
        ],
        [
          "Pods",
          inv.pods.map((x) => [
            x.name,
            x.phase +
              " · " +
              x.running +
              "/" +
              x.containers +
              " containers · " +
              x.restarts +
              " restarts · " +
              x.node,
          ]),
        ],
        [
          "Services",
          inv.services.map((x) => [
            x.name,
            x.address +
              " · ports " +
              x.ports.join(", ") +
              " · " +
              inv.pods.filter((p) => p.app && p.app === x.app).length +
              " matching pods",
          ]),
        ],
      ].map(([title, rows]) => (
        <section className="panel" key={String(title)}>
          <h2>{String(title)}</h2>
          {(rows as string[][]).map(([name, text]) => (
            <div className="line" key={name}>
              <b>{name}</b>
              <p>{text}</p>
            </div>
          ))}
          {!rows.length && <p>None found</p>}
        </section>
      ))}
    </div>
  );
}
function Deployments({ inv }: { inv: Inventory }) {
  return (
    <section className="panel">
      <div className="row">
        <h2>Deployments</h2>
        <small>{inv.namespace}</small>
      </div>
      {inv.deployments.map((d) => (
        <div key={d.name} className="line">
          <span className="flex gap-3 items-center">
            <Rocket size={18} className="blue" />
            <b>{d.name}</b>
          </span>
          <small>Revision {d.revision ?? "—"}</small>
          <small>{d.updated} updated</small>
          <Badge
            ok={d.available === d.desired && d.desired > 0}
            text={d.available + "/" + d.desired + " available"}
          />
        </div>
      ))}
      {!inv.deployments.length && <p>No deployments</p>}
    </section>
  );
}
function Analysis({ a }: { a: Data["analysis"] }) {
  return (
    <section className="panel">
      <div className="row">
        <h2>Anomaly detection</h2>
        <Badge
          ok={a.severity === "normal"}
          text={human(a.severity ?? a.state)}
        />
      </div>
      <p className="mt-4">
        Isolation Forest · {a.history ?? 0} prior samples · Score{" "}
        {a.isolation_score ?? "—"}
      </p>
      {!!a.signals?.length && <p>{a.signals.map(human).join(", ")}</p>}
      {a.related_events?.map((e) => (
        <p key={e.id}>
          Related event #{e.id} · {human(e.kind)}
        </p>
      ))}
    </section>
  );
}
function Content({
  review,
  page,
  data,
  go,
}: {
  review?: (id: number) => void;
  page: number;
  data: Data;
  go: (p: number) => void;
}) {
  const { inv, events, analysis, report, snapshots, samples } = data;
  const [q, filter] = useState("");
  const incidents = events.filter((e) =>
    [
      "degraded",
      "recovered",
      "manual_review",
      "rollback_applied",
      "deadline_exceeded",
      "anomaly",
    ].includes(e.kind),
  );
  switch (page) {
    case 1:
      return <Resources inv={inv} />;
    case 2:
      return (
        <>
          <Deployments inv={inv} />
          <section className="panel">
            <h2>Rollout & scaling history</h2>
            <Feed
              items={events.filter((e) =>
                /verified|replicas|scale_|rollback|deadline/.test(e.kind),
              )}
            />
          </section>
        </>
      );
    case 3:
      return (
        <>
          <Analysis a={analysis} />
          <section className="panel">
            <h2>Incident & recovery history</h2>
            <Feed items={incidents} review={review} />
          </section>
        </>
      );
    case 4:
      return report ? (
        <>
          <section className="panel">
            <h2>Security report · Last 24 hours</h2>
            {report.counts.map((c) => (
              <div key={c.kind} className="line">
                {human(c.kind)}
                <b>{c.total}</b>
              </div>
            ))}
            {!report.counts.length && <p>No events reported</p>}
          </section>
          <section className="panel">
            <h2>Recent audit records</h2>
            <Feed items={report.recent} />
          </section>
        </>
      ) : (
        <section className="panel">
          <ShieldCheck />
          <h2>Administrator access required</h2>
          <p>
            Sign in with an administrator token to view the security report.
          </p>
        </section>
      );
    case 5:
      return (
        <section className="panel">
          <h2>Inventory history</h2>
          <p>
            Snapshots record resource state only. They cannot restore
            application data.
          </p>
          {snapshots.map((s) => (
            <details key={s.id}>
              <summary>
                <b>Snapshot #{s.id}</b>
                <small>{new Date(s.captured_at).toLocaleString()}</small>
                <ChevronRight size={16} />
              </summary>
              <Resources inv={s.inventory} />
            </details>
          ))}
          {!snapshots.length && <p>No saved snapshots</p>}
        </section>
      );
    case 6:
      return (
        <section className="panel">
          <h2>Latest {events.length} events</h2>
          <input
            type="search"
            placeholder="Filter events or details"
            value={q}
            onChange={(e) => filter(e.target.value)}
          />
          <Feed
            logs
            items={events.filter((e) =>
              (human(e.kind) + JSON.stringify(e))
                .toLowerCase()
                .includes(q.toLowerCase()),
            )}
          />
        </section>
      );
    default:
      return (
        <>
          <Metrics samples={samples} inv={inv} open={() => go(1)} />
          <div className="split">
            <div className="stack">
              <Deployments inv={inv} />
              <Analysis a={analysis} />
            </div>
            <section className="panel">
              <div className="row">
                <h2>Recent activity</h2>
                <button className="link" onClick={() => go(6)}>
                  View all <ArrowRight size={14} />
                </button>
              </div>
              <Feed items={events.slice(0, 4)} />
            </section>
          </div>
        </>
      );
  }
}
function Console({
  session: s,
  logout,
}: {
  session: Session;
  logout: () => void;
}) {
  const [page, setPage] = useState(0),
    [drawer, show] = useState(false),
    [data, update] = useState<Data>(),
    [error, fail] = useState(""),
    [stamp, stampAt] = useState(""),
    [version, refresh] = useState(0),
    [busy, wait] = useState(false),
    [saving, save] = useState(false),
    [notice, notify] = useState("");
  const [dark, theme] = useState(localStorage.theme === "dark");
  function go(p: number) {
    setPage(p);
    show(false);
    notify("");
    window.scrollTo(0, 0);
  }
  useEffect(() => {
    let alive = true,
      timer: number;
    async function poll() {
      wait(true);
      try {
        const next = await load(s);
        if (alive) {
          update(next);
          stampAt(clock(new Date().toISOString()));
          fail("");
        }
      } catch (e) {
        if (alive) fail((e as Error).message);
      } finally {
        if (alive) {
          wait(false);
          timer = window.setTimeout(poll, 15000);
        }
      }
    }
    poll();
    return () => {
      alive = false;
      clearTimeout(timer);
    };
  }, [s, version]);
  async function review(id: number) {
    try {
      await api(s.token, "events/" + id + "/acknowledge", "POST");
      notify("Event #" + id + " acknowledged. Recovery state unchanged.");
      refresh((v) => v + 1);
    } catch (e) {
      notify((e as Error).message);
    }
  }
  async function capture() {
    save(true);
    try {
      const item = await api(s.token, "snapshots", "POST");
      notify("Inventory snapshot #" + item.id + " saved.");
      refresh((v) => v + 1);
    } catch (e) {
      notify((e as Error).message);
    } finally {
      save(false);
    }
  }
  const inv = data?.inv,
    ready = inv?.nodes.length && inv.nodes.every((n) => n.ready === "True");
  return (
    <div className={dark ? "shell dark" : "shell"}>
      {drawer && (
        <button
          className="overlay"
          aria-label="Close menu"
          onClick={() => show(false)}
        />
      )}
      <aside className={drawer ? "open" : ""}>
        <Brand />
        <div className="cluster">
          <Layers size={19} />
          <div>
            <b>kind-aegis</b>
            <small>Local Kubernetes</small>
          </div>
        </div>
        <nav>
          {pages.map((name, i) => {
            const Icon = icons[i];
            return (
              <div key={name}>
                {(i === 0 || i === 3) && (
                  <h3>{i === 0 ? "Infrastructure" : "Operations"}</h3>
                )}
                <button
                  aria-current={i === page ? "page" : undefined}
                  onClick={() => go(i)}
                >
                  <Icon size={18} />
                  {name}
                </button>
              </div>
            );
          })}
        </nav>
        <a
          href="http://127.0.0.1:3000/d/aegis"
          target="_blank"
          rel="noreferrer"
        >
          <Activity size={17} />
          Grafana
          <ArrowUpRight size={15} />
        </a>
        <div className="account">
          <i>{s.role[0].toUpperCase()}</i>
          <div>
            <b>{s.role === "admin" ? "Administrator" : "Viewer"}</b>
            <small>Local session</small>
          </div>
          <button aria-label="Sign out" title="Sign out" onClick={logout}>
            <LogOut size={17} />
          </button>
        </div>
      </aside>
      <div className="workspace">
        <header>
          <button
            className="hamb"
            aria-label="Open navigation"
            onClick={() => show(true)}
          >
            <Menu />
          </button>
          <span className="crumb">
            AegisCloud <ChevronRight size={15} />
          </span>
          <b>{pages[page]}</b>
          <div className="grow" />
          <small>
            {error
              ? "Disconnected"
              : stamp
                ? "Updated " + stamp
                : "Connecting…"}
          </small>
          <button
            title="Refresh"
            aria-label="Refresh"
            disabled={busy}
            onClick={() => refresh((v) => v + 1)}
          >
            <RefreshCw size={17} className={busy ? "animate-spin" : ""} />
          </button>
          <button
            title="Toggle theme"
            aria-label="Toggle theme"
            onClick={() => {
              localStorage.theme = dark ? "light" : "dark";
              theme(!dark);
            }}
          >
            {dark ? <Sun size={19} /> : <Moon size={18} />}
          </button>
        </header>
        <main className="stack">
          <div className="row title">
            <div>
              <div className="flex items-center flex-wrap gap-3">
                <h1>{page === 0 ? "Cluster overview" : pages[page]}</h1>
                {!page && inv && !error ? (
                  <Badge
                    ok={!!ready}
                    text={ready ? "Nodes ready" : "Check nodes"}
                  />
                ) : null}
              </div>
              <p>
                {inv?.namespace ?? "aegis-lab"} ·{" "}
                {inv
                  ? inv.pods.filter((p) => p.ready === "True").length +
                    "/" +
                    inv.pods.length +
                    " pods ready · "
                  : ""}
                Refreshes every 15s
              </p>
            </div>
            {s.role === "admin" && (page === 0 || page === 5) && (
              <button
                className="primary"
                disabled={saving || !data}
                onClick={capture}
              >
                <Camera size={17} />
                {saving ? "Saving…" : "Take snapshot"}
              </button>
            )}
          </div>
          {error && (
            <p className="warning" role="alert">
              {error} {data ? "Showing the last successful refresh. " : ""}
              Retrying automatically.
            </p>
          )}
          {notice && (
            <div className="panel row" role="status">
              {notice}
              <button onClick={() => notify("")} aria-label="Dismiss">
                <X size={16} />
              </button>
            </div>
          )}
          {page === 7 ? (
            <Backups session={s} />
          ) : data ? (
            <Content
              review={s.role === "admin" ? review : undefined}
              key={page}
              page={page}
              data={data}
              go={go}
            />
          ) : (
            !error && <p>Loading live cluster data…</p>
          )}
        </main>
      </div>
    </div>
  );
}
function App() {
  const [session, enter] = useState<Session>();
  return session ? (
    <Console session={session} logout={() => enter(undefined)} />
  ) : (
    <Login enter={enter} />
  );
}
createRoot(document.getElementById("root")!).render(<App />);
