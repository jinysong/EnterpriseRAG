# Why is a PostgreSQL UPDATE waiting for another transaction?

## Symptoms

A small write hangs while CPU remains low. Other requests touching the same rows queue behind it. Ordinary reads may still work, masking the impact.

## Diagnosis

In psql, run the following read-only checks.

```sql
SELECT pid, wait_event_type, wait_event, pg_blocking_pids(pid) AS blockers FROM pg_stat_activity WHERE wait_event_type='Lock';
```

Match the waiting process to its blocker IDs. Look up the blockers' application names, transaction ages and states. An idle transaction can retain locks after its last statement finishes. A long active migration may hold a lock across several operations.

## Resolution

Coordinate with the transaction owner to finish or safely roll back the blocking work. Keep future transactions short and move remote calls outside them. Verify the waiting list drains and a normal write completes.

## Escalation

Escalate if the blocker is unknown or a critical migration is involved. Supply blocker IDs, transaction ages, affected operation and wait duration without raw SQL values.
