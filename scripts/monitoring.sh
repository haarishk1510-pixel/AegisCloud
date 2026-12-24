#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
export KUBECONFIG="$PWD/.local/kubeconfig"
ns=aegis-monitoring
labctl() { kubectl --context kind-aegis "$@"; }
labctl create namespace "$ns" --dry-run=client -o yaml | labctl apply -f -
if [[ ! -s .local/grafana-password ]]; then
  openssl rand -hex 24 | tr -d '\n' > .local/grafana-password
fi
labctl -n "$ns" create secret generic grafana-admin --from-file=password=.local/grafana-password \
  --dry-run=client -o yaml | labctl apply --server-side -f -
.venv/bin/python infra/monitoring/render.py | labctl apply -f -
labctl -n "$ns" rollout status deployment --timeout=10m
