# Blocked transaction response

## Triage

**Trigger** · wait_event_type=Lock update waiting

Trace pg_blocking_pids from a waiting writer to the oldest blocker. Inspect transaction age and application name without exporting SQL parameters.

1. If blocker is idle in transaction, consider how a previous responder coordinated a rollback with the transaction owner.
2. If migration holds a long lock, review how the team rescheduled the migration into a controlled window.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Verify queued writers drain and a small write completes within the normal time budget.

**Escalation** · Send the database operations the timestamps, observed signal, branch tested and result. See `pg-locks.md` for the diagnostic procedure.
