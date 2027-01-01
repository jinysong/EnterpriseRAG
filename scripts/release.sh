#!/usr/bin/env bash
# Single-host deployment. Run inside one extracted release at a time.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
compose() {
  if docker compose version >/dev/null 2>&1; then docker compose "$@"
  else docker-compose "$@"
  fi
}
stop_children() {
  kill "$api_pid" "$ui_pid" 2>/dev/null || true
  wait "$api_pid" "$ui_pid" 2>/dev/null || true
}
case "${1:-}" in
  prepare|migrate)
    if [[ "$1" == prepare ]]; then
      if [[ ! -e .env ]]; then
        password=$(openssl rand -hex 24)
        printf 'POSTGRES_PASSWORD=%s\n' "$password" >.env
      fi
      uv sync --locked
      (cd frontend && npm ci && npm run build)
    fi
    compose up -d --wait db
    # A VM may see an empty bind mount even when the host has the SQL files.
    schema=$(compose exec -T db psql -XAt -v ON_ERROR_STOP=1 -U rag -d rag -c "SELECT count(*) FROM pg_tables WHERE schemaname='public' AND tablename IN ('documents','document_versions','chunks','embeddings')")
    case "$schema" in
      0) compose exec -T db psql -v ON_ERROR_STOP=1 -U rag -d rag < infrastructure/migrations/001_foundation.sql ;;
      4) ;;
      *) echo "Partial foundation schema. Inspect the database before migration." >&2; exit 1 ;;
    esac
    for migration in infrastructure/migrations/00[234]_*.sql; do
      compose exec -T db psql -v ON_ERROR_STOP=1 -U rag -d rag < "$migration"
    done
    ;;
  serve)
    .venv/bin/uvicorn backend.main:app --host 127.0.0.1 --no-access-log &
    api_pid=$!
    (cd frontend && exec node node_modules/next/dist/bin/next start -H 127.0.0.1) &
    ui_pid=$!
    trap stop_children EXIT
    trap 'exit 0' INT TERM
    while kill -0 "$api_pid" 2>/dev/null && kill -0 "$ui_pid" 2>/dev/null; do sleep 1; done
    exit 1
    ;;
  verify)
    curl -fsS --retry 8 --retry-delay 1 --retry-connrefused http://127.0.0.1:3000/api/ready
    curl -fsS http://127.0.0.1:3000/operations >/dev/null
    test "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:3000/api/documents)" = 401
    echo " · Proxy, schema and session boundary verified"
    ;;
  backup)
    mkdir -p backups
    target="backups/enterprise-$(date -u +%Y%m%dT%H%M%SZ).dump"
    compose exec -T db pg_dump -Fc -U rag rag > "$target.partial"
    compose exec -T db pg_restore --list < "$target.partial" >/dev/null
    mv "$target.partial" "$target"
    echo "$target"
    ;;
  *) echo "Usage: $0 prepare|migrate|serve|verify|backup" >&2; exit 2;;
esac
