"""Score a held-out observation using a bounded window of previous samples."""
import numpy as np
from sklearn.ensemble import IsolationForest

from .storage import connect, event

FIELDS = ("cpu_cores", "memory_bytes", "latency_ms")
MIN_HISTORY = 16
# Ignore sub-millicore, small page fluctuations and sub-millisecond jitter.
FLOORS = np.array([0.001, 262144, 1.0])


def score(history, observation):
    if len(history) < MIN_HISTORY:
        return {"state": "warming_up", "history": len(history)}
    baseline = np.asarray(history, dtype=float)
    current = np.asarray(observation, dtype=float)
    center = np.median(baseline, axis=0)
    spread = np.maximum(1.4826 * np.median(np.abs(baseline-center), axis=0), FLOORS)
    deviations = (current-center)/spread
    forest = IsolationForest(n_estimators=64, random_state=42, n_jobs=1).fit(baseline)
    unusual = float(-forest.score_samples([current])[0])
    # Independent guard for spikes in metrics that were constant during training.
    peak = float(np.max(deviations))
    alert = peak >= 6 or (peak >= 3 and unusual >= 0.55)
    severity = "normal"
    if alert:
        severity = "critical" if peak >= 12 else "high" if peak >= 6 else "warning"
    return dict(state="scored", history=len(history), severity=severity,
                isolation_score=round(unusual, 4),
                signals=[name for name, z in zip(FIELDS, deviations) if z >= 3],
                deviation={name: round(float(z), 2) for name, z in zip(FIELDS, deviations)})


def latest():
    with connect() as db:
        rows = db.execute("""
            SELECT *,extract(epoch FROM (now()-sampled_at))::float AS age
            FROM measurements WHERE sampled_at > now()-interval '2 hours'
            ORDER BY id DESC LIMIT 241
        """).fetchall()
        if not rows or rows[0]["age"] > 60:
            return {"state": "stale"}
        current = rows[0]
        related = db.execute("""
            SELECT id,kind FROM lab_events
            WHERE observed_at BETWEEN %s::timestamptz - interval '2 minutes' AND %s
              AND kind IN ('degraded','replicas_changed','rollback_applied','recovered')
            ORDER BY id DESC LIMIT 10
        """, (current["sampled_at"], current["sampled_at"])).fetchall()
    values = [[row[key] for key in FIELDS] for row in rows]
    return dict(sample_id=current["id"], sampled_at=current["sampled_at"].isoformat(),
                metrics=dict(zip(FIELDS, values[0])), related_events=related,
                **score(values[1:], values[0]))


def evaluate():
    result = latest()
    if result.get("severity", "normal") != "normal":
        event("anomaly", **result)
    return result
