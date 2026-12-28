# Why is EnterpriseRAG search empty when readiness is healthy?

## Symptoms

GET /ready returns 200 and source files exist locally, but POST /search returns an empty array. The demo may request clarification for every question before any model-generated answer is attempted.

## Diagnosis

In psql, run the following read-only checks.

```sql
SELECT model, count(*) FROM embeddings GROUP BY model;
SELECT count(*) FROM chunks;
```

Run these reads in the rag database. The readiness query uses LIMIT 0, so it does not count indexed content. Zero embeddings suggest the uploader has not completed. Vectors for only a different model suggest a provider switch. Confirm you are checking the same database as the API.

## Resolution

Run the seeder from the project root with the intended provider active. Check each upload status and repeat a known search. Verify the expected filename and revision appear, then repeat the upload to check unchanged detection.

## Escalation

Escalate if the active model has rows but no search hits. Include model name, document count, API port and a sanitized query.
