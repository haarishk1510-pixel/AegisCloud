#!/bin/bash
# Run only on a local lab Mac or an ephemeral Linux Actions runner.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
export PATH="$PWD/.local/bin:$PATH" CHECKPOINT_DISABLE=1 TF_IN_AUTOMATION=1
export KIND_EXPERIMENTAL_PROVIDER=docker
if [[ "$(uname -s)" = Darwin ]]; then
  export DOCKER_CONTEXT=colima-aegis
elif [[ "${GITHUB_ACTIONS:-}" != true ]]; then
  echo "Expected the local Mac or a GitHub Actions runner" >&2
  exit 1
fi
mkdir -p .local/provider-cache
export TF_PLUGIN_CACHE_DIR="$PWD/.local/provider-cache"
run=$(mktemp -d "$PWD/.local/ci.XXXXXXXX")
# Delete only this invocation's scratch directory and the cluster we created.
created=false
cleanup() {
  if [[ "$created" == true ]]; then
    kind delete cluster --name aegis-ci --kubeconfig "$KUBECONFIG"
  fi
  python3 -c 'import shutil,sys; shutil.rmtree(sys.argv[1])' "$run"
}
trap cleanup EXIT
export KUBECONFIG="$run/.local/ci-kubeconfig" TF_VAR_cluster=aegis-ci
dir="$run/infra/terraform"
mkdir -p "$run/.local" "$dir"
cp -R infra/terraform/{main.tf,modules,.terraform.lock.hcl} "$dir/"
tf() { terraform -chdir="$dir" "$@"; }
tf init -input=false -lockfile=readonly
tf validate
clusters=$(kind get clusters)
if grep -qx aegis-ci <<< "$clusters"; then
  echo 'Existing aegis-ci cluster left untouched' >&2
  exit 1
fi
kind create cluster --name aegis-ci --kubeconfig "$KUBECONFIG" --wait 180s \
  --image kindest/node:v1.37.0@sha256:a1ed56cfb0e7b93589bdf97c8cd566405a265939e3620fc4f5de89adff580ae5
created=true
tf apply -auto-approve -input=false
tf plan -input=false -detailed-exitcode
kubectl --context kind-aegis-ci apply --dry-run=server -f infra/hpa.yaml
bash scripts/demo.sh ci
bash scripts/verify_isolation.sh ci
