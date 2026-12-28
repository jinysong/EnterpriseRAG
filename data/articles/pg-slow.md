# Why did a PostgreSQL query become slow after a large import?

## Symptoms

One indexed lookup that normally finishes quickly now takes seconds. The table grew substantially or the distribution of values changed. Other queries may still meet their latency targets.

## Diagnosis

In psql, run the following read-only checks.

```sql
SELECT relname, n_live_tup, last_analyze, last_autoanalyze FROM pg_stat_user_tables ORDER BY n_live_tup DESC;
```

Compare statistics timestamps with the bulk load. Examine a plain EXPLAIN plan for a representative read using sanitized parameters. Check estimated rows and filter selectivity. A sequential scan can be reasonable when a query reads much of the table. Rule out lock waits before tuning plans.

## Resolution

Coordinate a statistics refresh if estimates are stale. Evaluate indexing or query changes with a representative dataset. Compare latency and rows examined under similar load and confirm write performance remains acceptable.

## Escalation

Escalate if statistics are fresh but the plan changes unpredictably. Include table size, parameter distribution and redacted before-and-after plans.
