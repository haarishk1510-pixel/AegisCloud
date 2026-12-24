#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
mkdir -p .local
export DOCKER_CONTEXT=colima-aegis
if ! docker volume inspect aegis-pg17 >/dev/null 2>&1; then
  if [[ ! -f .local/postgres.env ]]; then
    printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 32)" > .local/postgres.env
  fi
  docker volume create aegis-pg17
fi
if ! docker container inspect aegis-postgres >/dev/null 2>&1; then
  docker run -d --name aegis-postgres --restart unless-stopped \
    --memory 384m --cpus 0.75 -p 127.0.0.1:55432:5432 \
    --env-file .local/postgres.env -e POSTGRES_DB=aegis \
    -v aegis-pg17:/var/lib/postgresql/data postgres:17-alpine
else
  docker start aegis-postgres
fi
for attempt in {1..60}; do
  if docker exec aegis-postgres pg_isready -h 127.0.0.1 -U postgres -d aegis >/dev/null; then
    .venv/bin/python -m backend.bootstrap
    exit 0
  fi
  sleep 1
done
echo 'PostgreSQL startup timed out' >&2
exit 1
