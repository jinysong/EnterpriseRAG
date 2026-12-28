# Why does pgvector reject an embedding with a dimension mismatch?

## Symptoms

An indexing request fails after a model change while previously stored passages remain searchable. The database reports that the received vector width differs from the column definition.

## Diagnosis

In psql, run the following read-only checks.

```sql
SELECT model, vector_dims(embedding), count(*) FROM embeddings GROUP BY 1,2;
```

Compare stored dimensions with the new provider output length before insertion. The current schema expects 1536 values. The local adapter pads 384 coordinates with zeros. Inspect both the document and query adapters. Equal lengths alone do not establish compatible embedding spaces.

## Resolution

Restore the matching adapter or plan a versioned schema migration and reindex with one compatible model. Verify an interrupted update preserved the old revision, then confirm the replacement is searchable with the new query adapter.

## Escalation

Escalate if the provider shape varies across batches. Include model identifier, expected and observed widths and the point of failure without logging vectors.
