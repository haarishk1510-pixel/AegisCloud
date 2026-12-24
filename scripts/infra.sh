#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
export PATH="$PWD/.local/bin:$PATH" CHECKPOINT_DISABLE=1 TF_IN_AUTOMATION=1 TF_VAR_cluster=aegis
tf() { terraform -chdir=infra/terraform "$@"; }
[[ "$(kubectl --kubeconfig .local/kubeconfig --context kind-aegis get nodes -o name)" == node/aegis-control-plane ]]
tf init -input=false -lockfile=readonly
tf validate
case "${1:-plan}" in
  plan) tf plan -input=false -out=lab.tfplan ;;
  apply) tf apply -input=false lab.tfplan ;;
  drift) tf plan -input=false -detailed-exitcode ;;
  *) echo 'Use plan, apply or drift' >&2; exit 2 ;;
esac
