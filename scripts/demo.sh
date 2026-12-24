#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export KUBECONFIG="$PWD/.local/kubeconfig"
labctl() { kubectl --context kind-aegis -n aegis-lab "$@"; }
kubectl --context kind-aegis apply -f infra/demo.yaml
labctl rollout status deployment/demo --timeout=180s
labctl exec deployment/demo -- nslookup demo.aegis-lab.svc.cluster.local
labctl exec deployment/demo -- wget -q -T 10 -O - http://demo/ | grep -Fx AegisCloud
