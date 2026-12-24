# Infrastructure and delivery

Run commands from the repository root. The lab uses the dedicated Colima engine and Kind context. No registry push, cloud backend, remote credentials or hosted deployment is required.

## Tooling

`bash scripts/tools.sh` installs Terraform 1.17.3 and actionlint 1.7.12 under .local/bin after checking archive digests. The Linux CI path also installs Kind 0.33.0. The scripts set their own PATH. The Mac uses the existing Homebrew Kind. The provider lock file belongs in Git. State, saved plans, tokens and the entire .local directory stay out of Git.

## Everyday use

| Command | Effect |
|---|---|
| `bash scripts/check.sh` | Shell syntax, workflow lint, Terraform format and validation, dependency checks, Python tests and production frontend build |
| `bash scripts/infra.sh drift` | Read the live Terraform resources. Exit 0 means no drift, 2 means changes, 1 indicates an error. |
| `bash scripts/infra.sh plan` | Save a proposed change in infra/terraform/lab.tfplan for review |
| `bash scripts/infra.sh apply` | Apply the last reviewed saved plan to kind-aegis |
| `bash scripts/ci-cluster.sh` | Create a temporary local aegis-ci cluster, run deployment checks and remove the temporary cluster |
| `bash scripts/release.sh` | Run checks, stop on Terraform drift and deliver the demo to the permanent local lab |

Use the release script after setting up the Python and frontend dependencies and provisioning Terraform. It rebuilds the frontend assets served from disk. Restart FastAPI and workers separately after Python changes. The release does not install new database schemas.

## Ownership and recovery

Terraform manages aegis-lab, aegis-monitoring and both lab NetworkPolicies. The Kubernetes provider reads the local kubeconfig. The module labels namespaces by cluster and protects its resources from planned destruction. HPA owns replica count. The demo script builds an image tagged from the Dockerfile and startup script contents, loads it into Kind, renders the manifest and verifies the rollout. Applying infra/demo.yaml directly would leave the unrendered image tag in place.

If drift appears, inspect a fresh plan before applying. Stop if the plan would remove a resource or erase a configuration you intend to keep. Restore the desired configuration in Git first. After applying, rerun the drift check and verify DNS, HTTP and isolation. For a failed demo rollout, wait for the recovery worker, inspect event history and redeploy a reviewed working revision if necessary.

The existing lab has already been imported. For lost local state, preserve any remaining state and backup files first. If the four resources still exist but state is empty, initialize with `bash scripts/infra.sh drift` and review the proposed creations. Then import these existing objects without recreating them.

```sh
.local/bin/terraform -chdir=infra/terraform import 'module.lab.kubernetes_namespace_v1.space["aegis-lab"]' aegis-lab
.local/bin/terraform -chdir=infra/terraform import 'module.lab.kubernetes_namespace_v1.space["aegis-monitoring"]' aegis-monitoring
.local/bin/terraform -chdir=infra/terraform import module.lab.kubernetes_network_policy_v1.deny aegis-lab/lab-default-deny
.local/bin/terraform -chdir=infra/terraform import module.lab.kubernetes_network_policy_v1.demo aegis-lab/demo-http-dns
bash scripts/infra.sh drift
```

Import only objects missing from state. A clean cluster uses plan and apply without imports. Do not delete the cluster to resolve drift. The monitoring volumes live inside its node.

## GitHub Actions

The verification workflow is configured for main pushes, pull requests and manual dispatch. The hosted job is restricted to public repositories to avoid private runner charges. The Mac scripts remain usable in private repositories. No repository was published or connected. The workflow uses a read-only repository token and pinned action commits. It builds a disposable cluster with independent state, validates the HPA server-side and checks the demo and network policy. It does not install the full monitoring stack, run live console tests or reach the permanent Mac lab. The hosted run has not been exercised.

The local and CI jobs test access controls through functional checks. Trivy and Checkov scans are outside the implemented scope.
