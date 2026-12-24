#!/bin/bash
# Opt-in live lab evaluation. The demo will be briefly unavailable.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
out=$(mktemp -d "$PWD/.local/results.XXXXXXXX")
echo "Records in $out"
export PYTHONUNBUFFERED=1
python_bin=.venv/bin/python
"$python_bin" scripts/benchmark.py baseline > "$out/baseline.json"
"$python_bin" -m backend.drills load > "$out/scale.log" 2>&1 &
load_pid=$!
sleep 8
kill -0 "$load_pid"
"$python_bin" scripts/benchmark.py load > "$out/load.json"
wait "$load_pid"
grep verified "$out/scale.log"
"$python_bin" -m backend.resource_drill | tee "$out/resources.json"
bash scripts/rehearse.sh | tee "$out/recovery.jsonl"
"$python_bin" scripts/verify_monitoring.py
"$python_bin" scripts/verify_phase6.py
bash scripts/infra.sh drift
