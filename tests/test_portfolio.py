"""Check published samples without querying the local cluster."""
import json
from math import ceil, isfinite
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("scenario", ["baseline", "load"])
def test_published_latencies(scenario):
    report = json.loads((ROOT / "docs/results" / f"{scenario}.json").read_text())
    assert report["scenario"] == scenario and report["start"] < report["end"]
    assert set(report["results"]) == {"demo", "health", "events", "inventory"}
    for summary in report["results"].values():
        samples = sorted(summary["samples_ms"])
        assert len(samples) + summary["failures"] == 50
        assert all(isfinite(v) and v >= 0 for v in samples)
        for percentile in [50, 95]:
            expected = samples[ceil(len(samples) * percentile / 100) - 1]
            assert summary[f"p{percentile}_ms"] == expected


def test_no_runtime_state_in_demo_manifest():
    demo = (ROOT / "infra/demo.yaml").read_text()
    assert "replicas:" not in demo
    assert "namespace: aegis-lab" in demo
    assert "image: aegis-demo:local" in demo
