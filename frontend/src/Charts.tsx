import { useState, useId } from "react";
import {
  Cpu,
  MemoryStick,
  Timer,
  ArrowLeftRight,
  Box,
  Server,
  Network,
  ArrowRight,
} from "lucide-react";
import { clock, type Sample, type Inventory } from "./data";
const metrics = [
  {
    label: "CPU usage",
    unit: "mCPU",
    icon: Cpu,
    color: "#356dff",
    value: (s: Sample) => s.cpu_cores * 1000,
  },
  {
    label: "Memory",
    unit: "MiB",
    icon: MemoryStick,
    color: "#8b5cf6",
    value: (s: Sample) => s.memory_bytes / 1048576,
  },
  {
    label: "Proxy latency",
    unit: "ms",
    icon: Timer,
    color: "#00a58d",
    value: (s: Sample) => s.latency_ms,
  },
  {
    label: "Network I/O",
    unit: "KiB/s",
    icon: ArrowLeftRight,
    color: "#e98622",
    value: (s: Sample) =>
      s.rx_bps == null || s.tx_bps == null
        ? null
        : (s.rx_bps + s.tx_bps) / 1024,
  },
];
function Plot({
  samples,
  index,
  small = false,
}: {
  samples: Sample[];
  index: number;
  small?: boolean;
}) {
  const [hover, set] = useState<number | null>(null),
    id = useId();
  const m = metrics[index],
    v = samples.map(m.value),
    nums = v.filter((n) => n !== null);
  if (!nums.length)
    return (
      <div className={small ? "" : "empty"}>
        {!small && "No samples in this interval"}
      </div>
    );
  const max = Math.max(...nums) * 1.14 || 1,
    min = small ? Math.min(...nums) * 0.95 : 0;
  const ts = samples.map((s) => Date.parse(s.sampled_at)),
    span = ts.at(-1)! - ts[0] || 1;
  const pts = v.map((n, i) => ({
    x: ((ts[i] - ts[0]) / span) * 600,
    y: 150 - (((n ?? 0) - min) / (max - min)) * 145,
  }));
  const segments: number[][] = [];
  v.forEach((n, i) => {
    if (n === null) return;
    if (!i || v[i - 1] === null || ts[i] - ts[i - 1] > 35000) segments.push([]);
    segments.at(-1)!.push(i);
  });
  const h = hover != null && v[hover] != null ? hover : null;
  return (
    <div className={small ? "spark" : "plot"}>
      {!small &&
        [0, 1, 2, 3, 4].map((i) => (
          <div key={i} className="tick" style={{ top: i * 25 + "%" }}>
            <span>{((max * (4 - i)) / 4).toFixed(2)}</span>
          </div>
        ))}
      <svg
        viewBox="0 0 600 150"
        preserveAspectRatio="none"
        aria-label={m.label + " in " + m.unit}
        onPointerLeave={() => set(null)}
        onPointerMove={(e) => {
          if (small) return;
          const r = e.currentTarget.getBoundingClientRect(),
            x = (600 * (e.clientX - r.left)) / r.width;
          set(
            pts.reduce(
              (a, p, i) => (Math.abs(p.x - x) < Math.abs(pts[a].x - x) ? i : a),
              0,
            ),
          );
        }}
      >
        <defs>
          <linearGradient id={id} x2="0" y2="1">
            <stop stopColor={m.color} stopOpacity=".25" />
            <stop offset="1" stopColor={m.color} stopOpacity=".01" />
          </linearGradient>
        </defs>
        {segments.map((g) => {
          const path = g
            .map((i, j) => (j ? "L" : "M") + pts[i].x + "," + pts[i].y)
            .join(" ");
          return (
            <g key={g[0]}>
              <path
                d={
                  path +
                  " L" +
                  pts[g.at(-1)!].x +
                  ",150 L" +
                  pts[g[0]].x +
                  ",150Z"
                }
                fill={"url(#" + id + ")"}
              />
              <path
                d={path}
                stroke={m.color}
                strokeWidth={small ? 1.6 : 2.4}
                vectorEffect="non-scaling-stroke"
                strokeLinejoin="round"
                fill="none"
              />
              {g.length === 1 && (
                <circle
                  cx={pts[g[0]].x}
                  cy={pts[g[0]].y}
                  r="3"
                  fill={m.color}
                />
              )}
            </g>
          );
        })}
      </svg>
      {!small &&
        [0, 1, 2, 3, 4].map((i) => (
          <small key={i} style={{ left: i * 25 + "%" }}>
            {clock(new Date(ts[0] + (span * i) / 4).toISOString()).slice(0, 5)}
          </small>
        ))}
      {h != null && (
        <div className="cursor" style={{ left: pts[h].x / 6 + "%" }}>
          <b
            style={{
              left: pts[h].x > 300 ? "auto" : 0,
              right: pts[h].x > 300 ? 0 : "auto",
            }}
          >
            {clock(samples[h].sampled_at)} · {v[h]!.toFixed(3)} {m.unit}
          </b>
        </div>
      )}
    </div>
  );
}
export function Metrics({
  samples,
  inv,
  open,
}: {
  samples: Sample[];
  inv: Inventory;
  open: () => void;
}) {
  const [index, pick] = useState(0),
    [minutes, range] = useState(15);
  const last = samples.at(-1),
    fresh = last && Date.now() - Date.parse(last.sampled_at) < 60000;
  const slice = samples.filter(
    (s) => Date.now() - Date.parse(s.sampled_at) < minutes * 60000,
  );
  return (
    <>
      {!fresh && (
        <p className="warning">
          Telemetry unavailable or older than one minute. Charts show historical
          samples.
        </p>
      )}
      <div className="tiles">
        {metrics.map((m, i) => {
          const n = fresh ? m.value(last) : null;
          return (
            <button
              key={m.label}
              className="panel metric"
              aria-pressed={i === index}
              onClick={() => pick(i)}
            >
              <span className="flex items-center gap-2">
                <m.icon size={17} color={m.color} />
                {m.label}
              </span>
              <strong>
                {n?.toFixed(2) ?? "—"} <small>{m.unit}</small>
              </strong>
              <Plot samples={slice} index={i} small />
            </button>
          );
        })}
      </div>
      <div className="split">
        <section className="panel">
          <div className="row">
            <h2>
              {metrics[index].label} <small> / {metrics[index].unit}</small>
            </h2>
            <select
              aria-label="Time range"
              value={minutes}
              onChange={(e) => range(+e.target.value)}
            >
              {[5, 15, 60].map((t) => (
                <option key={t} value={t}>
                  Last {t} min
                </option>
              ))}
            </select>
          </div>
          <Plot index={index} samples={slice} />
        </section>
        <section className="panel">
          <div className="row">
            <h2>Topology</h2>
            <button className="link" onClick={open}>
              Resources <ArrowRight size={14} />
            </button>
          </div>
          <Topology inv={inv} />
        </section>
      </div>
    </>
  );
}
function Topology({ inv }: { inv: Inventory }) {
  const [i, set] = useState(1);
  const links = [
    { icon: Server, title: "Nodes", items: inv.nodes },
    { icon: Box, title: "Pods", items: inv.pods },
    { icon: Network, title: "Services", items: inv.services },
  ];
  return (
    <div className="map">
      <div
        className={[
          "flex justify-around relative",
          inv.pods.some((p) => inv.nodes.some((n) => n.name === p.node))
            ? "scheduled"
            : "",
          inv.pods.some(
            (p) => p.app && inv.services.some((s) => s.app === p.app),
          )
            ? "routed"
            : "",
        ].join(" ")}
      >
        {links.map(({ icon: Icon, title, items }, j) => (
          <button key={title} onClick={() => set(j)} aria-pressed={j === i}>
            <i>
              <Icon size={23} />
            </i>
            {items.length} {items.length === 1 ? title.slice(0, -1) : title}
          </button>
        ))}
      </div>
      <div className="selection">
        {links[i].items.map((x) => (
          <div key={x.name}>
            {x.name}
            {"phase" in x
              ? " · " + x.phase
              : "address" in x
                ? " · " + x.address
                : x.ready === "True"
                  ? " · Ready"
                  : " · Not ready"}
          </div>
        ))}
        {!links[i].items.length && "None found"}
      </div>
    </div>
  );
}
