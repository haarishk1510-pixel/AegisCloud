export type Inventory = {
  cluster: string;
  namespace: string;
  nodes: { name: string; ready: string }[];
  pods: {
    name: string;
    node: string;
    app: string;
    phase: string;
    ready: string;
    containers: number;
    running: number;
    restarts: number;
  }[];
  deployments: {
    name: string;
    desired: number;
    available: number;
    updated: number;
    revision?: string;
  }[];
  services: { name: string; app: string; address: string; ports: number[] }[];
};
export type Entry = {
  id: number;
  observed_at: string;
  reviewed_at?: string;
  kind: string;
  details: Record<string, unknown>;
};
export type Sample = {
  sampled_at: string;
  cpu_cores: number;
  memory_bytes: number;
  latency_ms: number;
  rx_bps: number | null;
  tx_bps: number | null;
};
export type Data = {
  inv: Inventory;
  events: Entry[];
  samples: Sample[];
  snapshots: { id: number; captured_at: string; inventory: Inventory }[];
  analysis: {
    state: string;
    severity?: string;
    signals?: string[];
    history?: number;
    isolation_score?: number;
    related_events?: { id: number; kind: string }[];
  };
  report?: { counts: { kind: string; total: number }[]; recent: Entry[] };
};
export type Session = { token: string; role: "admin" | "viewer" };
export async function api(token: string, path: string, method = "GET") {
  const response = await fetch("/api/" + path, {
    headers: { Authorization: "Bearer " + token },
    method,
    cache: "no-store",
    signal: AbortSignal.timeout(
      path.startsWith("backups") && method === "POST" ? 300000 : 14000,
    ),
  });
  if (!response.ok)
    throw new Error(
      response.status === 401
        ? "Invalid access token."
        : "Could not load " + path.split("?")[0] + " (" + response.status + ")",
    );
  return response.json();
}
export async function load(s: Session): Promise<Data> {
  const read = (path: string) => api(s.token, path);
  const [inv, events, samples, snapshots, analysis, report] = await Promise.all(
    [
      read("inventory"),
      read("events?limit=100"),
      read("measurements"),
      read("snapshots?limit=100"),
      read("anomalies/latest"),
      s.role === "admin" ? read("security/report") : undefined,
    ],
  );
  return { inv, events, samples, snapshots, analysis, report };
}
export const clock = (t: string) =>
  new Date(t).toLocaleTimeString("en-GB", { hour12: false });
export const human = (name: string) =>
  name.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
