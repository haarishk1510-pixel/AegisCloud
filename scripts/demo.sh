#!/bin/bash
# Build and load a content-tagged image into one dedicated Kind cluster.
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-local}" in
  local)
    export DOCKER_CONTEXT=colima-aegis KUBECONFIG="$PWD/.local/kubeconfig"
    cluster=aegis ;;
  ci)
    : "${KUBECONFIG:?CI requires its own kubeconfig}"
    cluster=aegis-ci ;;
  *) exit 2 ;;
esac
export KIND_EXPERIMENTAL_PROVIDER=docker
labctl() { kubectl --context "kind-$cluster" -n aegis-lab "$@"; }
[[ "$(labctl get nodes -o name)" == "node/$cluster-control-plane" ]]
[[ "$(labctl get namespace aegis-lab -o 'jsonpath={.metadata.labels.aegis\.local/cluster}')" == "$cluster" ]]
tag=$(cat demo/Dockerfile demo/start.sh | shasum -a 256 | cut -c1-16)
image="aegis-demo:$tag"
docker build -t "$image" demo
kind load docker-image "$image" --name "$cluster"
render() { sed "s|image: aegis-demo:local|image: $image|" infra/demo.yaml; }
render | labctl apply --dry-run=server -f -
render | labctl apply -f -
labctl rollout status deployment/demo --timeout=180s
[[ "$(labctl get deployment demo -o 'jsonpath={.spec.template.spec.containers[0].image}')" == "$image" ]]
labctl exec deployment/demo -- nslookup demo.aegis-lab.svc.cluster.local
for attempt in {1..12}; do
  if labctl exec deployment/demo -- wget -q -T 4 -O - http://demo/ | grep -Fx AegisCloud; then
    labctl exec deployment/demo -- wget -q -T 4 -O - 'http://demo/cgi-bin/request?release' | grep -Fx AegisCloud
    exit 0
  fi
  sleep 2
done
exit 1
