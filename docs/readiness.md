# Investigate a readiness failure

Record the UTC time, HTTP status, reason, and most recent change. Run checks from the repository root.

1. **Both probes fail to connect.** Check the Uvicorn process and port. An HTTP connection failure occurs before any database query.
2. **Only readiness fails.** Use the response reason to choose the next check.

| Reason | Check | Recovery |
| --- | --- | --- |
| missing_configuration | Confirm .env defines POSTGRES_PASSWORD without printing its value. | Restore the local setting and restart Uvicorn. |
| database_unavailable | Run `docker compose ps` and `docker compose logs --tail 30 db`. Check the published port against POSTGRES_PORT. | Start a stopped service. If authentication fails, restore the original password for this volume. Editing .env does not change existing database roles. |
| schema_unavailable | Run `docker compose exec db psql -U rag -d rag -c '\dt' -c '\dx'`. Look for five application tables (including chat_turns), documents.index_text and vector. | Review initialization logs. If all application tables are absent, apply the initial migration below. For partial state, preserve the volume and investigate before changing it. |

```sh
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U rag -d rag < infrastructure/migrations/001_foundation.sql
```

On an existing Step 2 volume, apply only the workspace migration. On a new volume, both scripts run automatically.

```sh
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U rag -d rag < infrastructure/migrations/002_workspace.sql
```

Verify both probes return 200 and rerun the live test. If the failure persists, escalate with the commit ID, timestamps, redacted logs, and probe results. Keep credentials and raw configuration out of the report.
