# Why does PostgreSQL report too many clients already?

## Symptoms

Fresh connections fail during traffic spikes while established sessions continue working. Scaling application replicas can multiply the number of connections even if traffic stays flat.

## Diagnosis

In psql, run the following read-only checks.

```sql
SHOW max_connections;
SELECT application_name, state, count(*) FROM pg_stat_activity GROUP BY 1,2 ORDER BY 3 DESC;
```

Use an existing monitoring session. Compare the sum of per-process pool limits across replicas with available server slots. Separate active sessions from idle sessions and idle transactions. A client pool acquisition timeout can occur even when PostgreSQL has free slots.

## Resolution

Bound pool sizes to leave capacity for maintenance and other applications. Correct connection leaks and use bounded queues. Check that new requests obtain connections promptly during representative traffic and that sessions return to the pool.

## Escalation

Escalate if connections keep growing after traffic falls. Share counts by application and state, recent replica changes and pool limits.
