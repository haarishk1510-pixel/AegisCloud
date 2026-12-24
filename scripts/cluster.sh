#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
mkdir -p .local
export DOCKER_CONTEXT=colima-aegis KUBECONFIG="$PWD/.local/kubeconfig"
export KIND_EXPERIMENTAL_PROVIDER=docker
colima start aegis --cpu 4 --memory 6 --disk 24 --vm-type vz --mount none --activate=false
docker info --format '{{.Architecture}} {{.ServerVersion}}'
clusters=$(kind get clusters)
if ! grep -qx aegis <<< "$clusters"; then
  kind create cluster --name aegis --wait 180s --kubeconfig "$KUBECONFIG"
else
  kind export kubeconfig --name aegis --kubeconfig "$KUBECONFIG"
fi
bash scripts/preflight.sh --ready
kubectl --context kind-aegis -n kube-system rollout status deployment/coredns --timeout=120s
