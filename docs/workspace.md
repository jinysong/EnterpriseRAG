# Troubleshoot the support workspace

## Start with one request

Compare the direct API and the UI proxy. A successful direct call coupled with a failed proxy call narrows the issue to the web process or forwarding path.

```sh
curl -i http://127.0.0.1:8000/ready
curl -i http://127.0.0.1:3000/api/ready
```

Copy the X-Request-ID header for a handled API failure. Successful chats persist their ID with the answer. Failed uploads do not create chat records. To inspect a flagged answer without selecting the question or response body, run this in psql with the ID from the assistant.

```sql
SELECT request_id, created_at, model, feedback, result->>'status' AS decision,
       jsonb_array_length(result->'sources') AS citations
FROM chat_turns
WHERE request_id = '00000000-0000-0000-0000-000000000000';
```

## Reproduced defects

### TXT file rejected as an empty article

A two-line text log containing `# ERROR E302 control plane unavailable` and `# Retry count 3` returned 422 through the Next.js proxy. The body reported zero usable chunks. The file had bytes and decoded correctly. Calling the parser directly reproduced the failure before embedding.

Both lines were consumed as Markdown headings. Dispatching on file format before Markdown parsing preserves the two literal lines. The same input then returned 200, produced one chunk and was retrievable by E302. The PDF control case used a blank first page followed by a hash-prefixed line. Search returned Page 2. Run `uv run --locked python -m pytest -q backend/tests/test_workspace.py` to repeat the parser checks.

### Readiness budget regression

The first workspace probe ran two SQL statements to check the old and new tables. The suite reported 21 passes and one failure in test_ready_checks_schema. Both statements succeeded, but the extra round trip violated the existing check. The current statement references chat_turns in a common table expression and validates retrieval fields with LIMIT 0. The test now checks both the call count and referenced objects.

## Expected failure modes

| Observation | Evidence and recovery |
| --- | --- |
| /ready returns schema_unavailable | Check the [migration runbook](readiness.md). Restarting an initialized volume will not apply a new initialization script. |
| Reindex is disabled | The legacy record has no stored index text. Seed unchanged bundled articles or upload the source again. |
| A stale action returns 409 | Another action replaced that revision. Refresh the library and inspect the newer version before retrying. |
| A saved link returns 404 | Reindexing retires chunk IDs. Reopen the chat to read the archived excerpt and ask again for current advice. |
| A PDF has no searchable text | Extract or OCR the content locally. Compare the result with the original before uploading. |
| UI reports an error after upload | Check the current inventory first. A lost HTTP response does not establish whether the transaction committed. |

After handling a case, compare the expected source in /search to the actual answer and rerun the labeled evaluation. A passing HTTP status alone is insufficient.
