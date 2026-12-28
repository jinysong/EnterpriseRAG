# Why does PostgreSQL reject the application password after an environment change?

## Symptoms

The application reports password authentication failed after a secret rotation or container recreation. A local socket session inside the database container may still work.

## Diagnosis

```sh
pg_isready -h 127.0.0.1 -p 55432
psql -h 127.0.0.1 -p 55432 -U rag -d rag -W -c 'SELECT current_user'
```

Adapt the example port, role and database to the actual application. Enter credentials only at the private prompt. A successful readiness check only establishes server availability. Existing Docker data volumes retain initialized roles when environment files change.

## Resolution

Reconcile the application's approved secret version with the database role through the normal rotation procedure. Reload stale worker configuration and verify a new TCP session from the application runtime. Keep the existing volume intact.

## Escalation

Escalate if new sessions fail with the confirmed role and endpoint. Provide SQLSTATE, rotation timestamp and affected instance names without password values.
