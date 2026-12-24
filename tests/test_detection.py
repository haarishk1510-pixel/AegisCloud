"""Deterministic synthetic samples only. No writes to the live database."""
import numpy as np
import pytest

from backend import detection


def test_warming_up():
    assert detection.score([], [0, 0, 0])["state"] == "warming_up"


@pytest.mark.parametrize("feature", range(3))
def test_constant_baseline_spike(feature):
    baseline = np.array([.002, 2_000_000, 3.0])
    current = baseline.copy()
    current[feature] += 14 * detection.FLOORS[feature]
    result = detection.score([baseline]*20, current)
    assert result["signals"] == [detection.FIELDS[feature]]
    assert result["severity"] == "critical"


def test_correlation_retained_in_alert(monkeypatch):
    alert = {"severity": "high", "related_events": [{"id": 42, "kind": "degraded"}]}
    stored = []
    monkeypatch.setattr(detection, "latest", lambda: alert)
    monkeypatch.setattr(detection, "event", lambda kind, **kw: stored.append((kind, kw)))
    detection.evaluate()
    assert stored == [("anomaly", alert)]


def test_synthetic_holdout():
    rng = np.random.default_rng(42)
    def normal(size):
        return rng.lognormal(np.log([0.005, 4_000_000, 4]), [0.21, 0.09, 0.25], (size, 3))

    history = normal(120)
    clean = normal(60)
    spikes = normal(30)
    for i, row in enumerate(spikes):
        row[i % 3] *= 4
    fp = sum(detection.score(history, x)["severity"] != "normal" for x in clean)
    tp = sum(detection.score(history, x)["severity"] != "normal" for x in spikes)
    print(f"Synthetic holdout: false alerts {fp}/60, detected {tp}/30")
    assert fp <= 6 and tp >= 27
