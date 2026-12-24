#!/bin/bash
# Pinned project-local tools for Apple Silicon and the Linux CI runner.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
mkdir -p .local/bin .local/tools
cd .local/tools
case "$(uname -s)-$(uname -m)" in
  Darwin-arm64)
    platform=darwin_arm64
    terraform_sha=1ec818694f4905a016f34daf131ea6e8a058d1c8fb031eca3b63a19d1f22d184
    lint_sha=aba9ced2dee8d27fecca3dc7feb1a7f9a52caefa1eb46f3271ea66b6e0e6953f ;;
  Linux-x86_64)
    platform=linux_amd64
    terraform_sha=c020da3e2b9e6ab1484119034bfe4233aa2b1669fc10e2455edded020ccd0510
    lint_sha=8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8 ;;
  *) echo 'Unsupported tool platform' >&2; exit 1 ;;
esac
fetch() {
  if [[ ! -f "$1" ]]; then
    curl --max-time 240 --retry 2 -fsSL "$2/$1" -o "$1.part"
    mv "$1.part" "$1"
  fi
  printf '%s  %s\n' "$3" "$1" | shasum -a 256 -c -
}
archive="terraform_1.17.3_$platform.zip"
fetch "$archive" https://releases.hashicorp.com/terraform/1.17.3 "$terraform_sha"
unzip -oq "$archive" terraform -d ../bin
archive="actionlint_1.7.12_$platform.tar.gz"
fetch "$archive" https://github.com/rhysd/actionlint/releases/download/v1.7.12 "$lint_sha"
tar -xzf "$archive" -C ../bin actionlint
if [[ "$platform" == linux_amd64 ]]; then
  fetch kind-linux-amd64 https://github.com/kubernetes-sigs/kind/releases/download/v0.33.0 aee6151561422756b764a4ae28e7f44cda5af5a9eead3cc9985112b1de8d8e0d
  install -m 700 kind-linux-amd64 ../bin/kind
fi
