#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
export DOCKER_CONTEXT=colima-aegis
mkdir -p .local/minio-build .local/backups
image=aegis-minio:2025-10-15
if ! docker image inspect "$image" >/dev/null 2>&1; then
  archive=.local/minio-build/source.tar.gz
  if [[ ! -s $archive ]]; then
    curl --retry 3 -fsSL https://codeload.github.com/minio/minio/tar.gz/refs/tags/RELEASE.2025-10-15T17-29-55Z -o "$archive.part"
    mv "$archive.part" "$archive"
  fi
  echo "be6d0bd3696c3a13a35f02d3a0280b64319c67918b4501c5c3d87f96d000085c  $archive" | shasum -a 256 -c -
  docker build -f infra/backup/Dockerfile -t "$image" .local/minio-build
fi
if ! docker volume inspect aegis-minio-data >/dev/null 2>&1; then
  if [[ ! -s .local/minio.env ]]; then
    printf 'MINIO_ROOT_USER=%s\nMINIO_ROOT_PASSWORD=%s\n' "$(openssl rand -hex 10)" "$(openssl rand -hex 32)" > .local/minio.env
  fi
  docker volume create aegis-minio-data
fi
test -s .local/minio.env
if docker container inspect aegis-minio >/dev/null 2>&1; then
  docker start aegis-minio
else
  docker run -d --name aegis-minio --restart unless-stopped --memory 512m --cpus 0.75 \
    --env-file .local/minio.env -e MINIO_BROWSER=off -e GOMEMLIMIT=350MiB \
    -p 127.0.0.1:59000:9000 -v aegis-minio-data:/data "$image"
fi
for n in {1..45}; do
  if curl -fsS --max-time 2 http://127.0.0.1:59000/minio/health/ready >/dev/null 2>&1; then
    echo "MinIO ready"
    exit 0
  fi
  sleep 1
done
echo "MinIO did not become ready" >&2
exit 1
