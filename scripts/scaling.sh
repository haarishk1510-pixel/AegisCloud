#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export KUBECONFIG="$PWD/.local/kubeconfig"
labctl() { kubectl --context kind-aegis "$@"; }
ip=$(labctl get node aegis-control-plane -o 'jsonpath={.status.addresses[?(@.type=="InternalIP")].address}')
mkdir -p .local/ms
(
  cd .local/ms
  for file in kustomization.yaml apiservice.yaml deployment.yaml rbac.yaml service.yaml; do
    curl --retry 2 --max-time 20 -fsSL "https://raw.githubusercontent.com/kubernetes-sigs/metrics-server/v0.8.1/manifests/base/$file" -o "$file"
  done
  shasum -a 256 -c ../../infra/metrics.sha256
  docker --context colima-aegis exec aegis-control-plane cat /var/lib/kubelet/pki/kubelet.crt > kubelet.crt
  cat >> kustomization.yaml <<YAML

configMapGenerator:
- name: aegis-kubelet-ca
  namespace: kube-system
  files: [kubelet.crt]
patches:
- path: patch.yaml
YAML
  cat > patch.yaml <<YAML
apiVersion: apps/v1
kind: Deployment
metadata:
  name: metrics-server
  namespace: kube-system
spec:
  template:
    spec:
      hostAliases:
      - ip: "$ip"
        hostnames: [aegis-control-plane]
      volumes:
      - name: ca
        configMap:
          name: aegis-kubelet-ca
      containers:
      - name: metrics-server
        image: registry.k8s.io/metrics-server/metrics-server:v0.8.1
        args:
        - --cert-dir=/tmp
        - --secure-port=10250
        - --kubelet-preferred-address-types=Hostname
        - --kubelet-certificate-authority=/ca/kubelet.crt
        - --metric-resolution=15s
        resources:
          limits: {cpu: 300m, memory: 256Mi}
        volumeMounts:
        - name: ca
          mountPath: /ca
          readOnly: true
YAML
  labctl apply -k .
)
labctl -n kube-system rollout status deploy/metrics-server --timeout=180s
labctl wait --for=condition=Available apiservice/v1beta1.metrics.k8s.io --timeout=90s
bash scripts/demo.sh
labctl apply -f infra/hpa.yaml
