#!/bin/bash
# Test the policy with a disposable, non-demo client in the dedicated namespace.
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-local}" in
  local) cluster=aegis; export KUBECONFIG="$PWD/.local/kubeconfig" ;;
  ci) cluster=aegis-ci; : "${KUBECONFIG:?CI kubeconfig required}" ;;
  *) exit 2 ;;
esac
labctl() { kubectl --context "kind-$cluster" -n aegis-lab "$@"; }
[[ "$(labctl get nodes -o name)" == "node/$cluster-control-plane" ]]
ip=$(labctl get svc demo -o jsonpath='{.spec.clusterIP}')
[[ "$(labctl exec deploy/demo -- wget -qT 4 -O- "http://$ip/")" == AegisCloud ]]
image=$(labctl get deploy/demo -o 'jsonpath={.spec.template.spec.containers[0].image}')
[[ "$image" =~ ^aegis-demo:[a-f0-9]{16}$ ]]
client=$(labctl create -f - -o name <<YAML
apiVersion: v1
kind: Pod
metadata:
  generateName: isolation-check-
  labels: {app: isolation-check}
spec:
  restartPolicy: Never
  activeDeadlineSeconds: 60
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    seccompProfile: {type: RuntimeDefault}
  containers:
    - name: client
      image: "$image"
      imagePullPolicy: Never
      command: ["sleep", "50"]
      securityContext:
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
        capabilities: {drop: ["ALL"]}
      resources:
        requests: {cpu: 1m, memory: 2Mi}
        limits: {cpu: 25m, memory: 16Mi}
YAML
)
trap 'labctl delete "$client" --wait=false' EXIT
labctl wait --for=condition=Ready "$client" --timeout=30s
labctl exec "$client" -- sh -c '
  result=$(wget -T 3 -O- "$1" 2>&1) && exit 1
  echo "$result" | grep -Ei "timed out|timeout|permission denied|not permitted"
' sh "http://$ip/"
[[ "$(labctl exec deploy/demo -- wget -qT 4 -O- "http://$ip/")" == AegisCloud ]]
echo "Demo reachable by demo pods. Policy test client blocked."
