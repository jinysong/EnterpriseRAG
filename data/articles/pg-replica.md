# Why does a PostgreSQL replica return stale data after a write?

## Symptoms

A successful write is visible on the primary but a following read intermittently shows the old record. The issue becomes clearer when comparing read endpoints during heavy updates.

## Diagnosis

In psql, run the following read-only checks.

```sql
SELECT pg_is_in_recovery(), pg_last_xact_replay_timestamp();
SELECT application_name, state, replay_lag FROM pg_stat_replication;
```

Run the first query on the read endpoint and the second on the primary with monitoring access. Identify whether the reader is a standby. An old replay timestamp on a quiet database alone cannot establish backlog. Compare WAL positions and check application caches too.

## Resolution

Use the primary for operations that require immediate read-after-write consistency. Investigate sustained replication backlog or replay contention. Verify that a known committed update appears on the intended replica within the agreed delay.

## Escalation

Escalate if replay positions stop advancing during active writes. Include replica identity, lag trend, write rate and observed consistency impact.
