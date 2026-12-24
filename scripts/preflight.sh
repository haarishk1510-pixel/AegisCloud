#!/bin/bash
# Read-only inventory. --ready additionally requires the Phase 2 runtime.
set -eu
case "${1:-}" in
  ""|--ready) ;;
  *) echo "Usage: $0 [--ready]" >&2; exit 2 ;;
esac
cd "$(dirname "$0")/.."
sw_vers
uname -m
sysctl hw.model machdep.cpu.brand_string hw.ncpu hw.memsize kern.hv_support || echo "Hardware details unavailable in this shell" >&2
df -h .
missing=0
for tool in docker kubectl colima kind; do
  command -v "$tool" || { echo "Missing: $tool"; missing=1; }
done
for tool in brew git gh node npm python3 pytest helm terraform trivy checkov playwright psql prometheus grafana loki minio; do
  command -v "$tool" || echo "Not on PATH: $tool"
done
if [[ "${1:-}" == --ready ]]; then
  [[ "$missing" == 0 ]] || exit 1
  docker --context colima-aegis info --format '{{.ServerVersion}}'
  kubectl --kubeconfig "$PWD/.local/kubeconfig" --context kind-aegis get --raw=/readyz
  echo
  kubectl --kubeconfig "$PWD/.local/kubeconfig" --context kind-aegis wait --for=condition=Ready nodes --all --timeout=60s
fi
