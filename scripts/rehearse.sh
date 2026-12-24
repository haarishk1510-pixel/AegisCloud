#!/bin/bash
# Repeat just the availability drills with the worker running.
set -euo pipefail
cd "$(dirname "$0")/.."
for mode in pod liveness rollout; do
  sleep 6
  .venv/bin/python -m backend.drills "$mode"
done
