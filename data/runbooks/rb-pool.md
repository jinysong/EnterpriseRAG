# Connection pool exhaustion

## Triage

**Trigger** · SQLSTATE 53300 too_many_connections

Compare server connection counts with aggregate pool limits. Distinguish server rejection from a timeout waiting for a client-side pool slot.

1. If replica expansion multiplied idle sessions, consider how a previous responder reduced each worker pool budget.
2. If handles remain checked out after requests finish, review how the team fixed the connection release path.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Measure acquisition time during representative traffic and check that sessions return to baseline.

**Escalation** · Send the database operations the timestamps, observed signal, branch tested and result. See `pg-connections.md` for the diagnostic procedure.
