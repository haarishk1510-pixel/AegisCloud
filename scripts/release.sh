#!/bin/bash
# Explicit local delivery. Never connect a hosted workflow to the permanent lab.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "$(uname -s)" == Darwin && -z "${GITHUB_ACTIONS:-}" ]]
bash scripts/check.sh
bash scripts/infra.sh drift
bash scripts/demo.sh
bash scripts/verify_isolation.sh
kubectl --kubeconfig .local/kubeconfig --context kind-aegis -n aegis-lab get deployments,pods,services,hpa
