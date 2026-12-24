#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.local/bin:$PATH" CHECKPOINT_DISABLE=1
for file in scripts/*.sh; do bash -n "$file"; done
sh -n demo/start.sh
actionlint .github/workflows/*.yml
terraform -chdir=infra/terraform fmt -recursive -check
terraform -chdir=infra/terraform init -input=false -backend=false -lockfile=readonly
terraform -chdir=infra/terraform validate
.venv/bin/python -m compileall -q backend scripts infra/monitoring
.venv/bin/python -m pip check
.venv/bin/python -m pytest -q
npm --prefix frontend run build
