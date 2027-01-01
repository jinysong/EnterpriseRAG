# Incident reports and recovery drills

These are controlled exercises. No customer incidents or provider charges occurred. Run the following against a migrated local database. [The drill suite](../backend/tests/test_drills.py) uses temporary workspaces and in-process faults. It prints request IDs and stage timings before cleanup. There is no production fault endpoint.

```sh
LIVE_DB=1 uv run --locked python -m pytest -qs backend/tests/test_drills.py backend/tests/test_access.py
```

Use **Operations** for retained requests. Start from the request ID, verify scope and time, and compare a failing request with a successful control. The suggested next check is a hypothesis. Preserve the ID, UTC time, impact and verification result in the handoff. Exclude cookies, document bodies and customer identifiers.

## 01 · Database unavailable

**Impact and detection.** Answer requests failed with 503. Liveness stayed 200 while readiness returned 503. The failing request ID was present in the API warning log even though the trace store was unreachable.

**Cause and recovery.** A simulated PostgreSQL connection failure prevented account lookup. Restoring the connection restored readiness and a successful ask. The [CI outage check](../.github/workflows/foundation.yml) separately stops and restarts an isolated real database.

**Prevention.** Monitor readiness separately from process health. Follow the [database runbook](readiness.md) before restarting a healthy API. Export logs outside the database failure domain.

## 02 · Hosted generation throttled

**Impact and detection.** Retrieval returned a candidate but the answer failed with 503. The generation trace recorded upstream 429. A local limit instead returns 429 directly.

**Cause and recovery.** An in-memory provider returned 429 twice. The adapter stopped after one retry. Restoring the simulated quota produced a generated answer with a validated citation. Do not replay a batch while the provider is still throttling.

**Prevention.** Check upstream limits and concurrency. Test long Retry-After values separately. The adapter skips a delay above two seconds. Use coordinated limits before adding more workers.

## 03 · Persuasive answer without authority

**Impact and detection.** A technical procedure could be mistaken for change authorization. The Step 4 approval case scored 0.74669. In this drill identical vectors produce a perfect cosine match, allowing us to test the decision independently of ranking.

**Cause and recovery.** Relevance alone cannot identify an approver. The authority check returned clarification and zero citations even at 1.0. Confirm that an ordinary technical rollout question still passes.

**Prevention.** Keep unsupported questions and benign controls in [regression evaluation](../evaluations/guardrails.py). Treat the separate HTTP 504 citation miss as a selection issue.

## 04 · Slow answer with a successful response

**Impact and detection.** Users waited longer despite a 200. One local run recorded 85.03 ms embedding, 14.65 ms retrieval and 0.04 ms answer selection. These timings illustrate a synthetic delay.

**Cause and recovery.** The embedding stub slept for 80 ms. Removing the delay restored the normal path. Compare multiple warm calls before concluding that retrieval needs a new index.

**Prevention.** Compare stage timings against a baseline under similar load. Track cold starts separately and avoid adding nested generation time to answer time twice.

## 05 · Failed ingestion

**Impact and detection.** A new upload returned 422 and the ingestion error count rose by one. Users could still search the previous revision.

**Cause and recovery.** The replacement file was empty. Verify extraction, encoding, format, size and guardrail messages before calling the embedding provider. Resubmit a corrected nonempty file and verify the new revision.

**Prevention.** Validate source exports before upload. Keep the last successful revision until the replacement transaction commits.

## 06 · Stale instructions in the index

**Impact and detection.** The expected relay changed to blue while search still returned amber. Search was technically healthy. The selected chunk belonged to revision one.

**Cause and recovery.** The source change had never reached the database. Reindexing stored text alone would repeat the old content. Upload the corrected source under the same filename. The drill confirms revision two, blue instructions and 404 for the old passage link.

**Prevention.** Compare source hashes and last successful ingestion with the source of record. Verify one distinguishing fact after changes.

## 07 · Access revoked after an answer

**Impact and detection.** A reader could have retained access through a saved answer after a role change. The [isolation test](../backend/tests/test_access.py) first establishes successful access and then raises the minimum role.

**Cause and recovery.** A history snapshot is another copy of evidence. The application rechecks current access. All four search methods excluded the document, the old URL returned 404 and the answer was masked. Another workspace with the same filename remained isolated.

**Prevention.** Apply the same control to new export paths. Permission changes cannot recall text already displayed or copied.

## 08 · Estimated spend increased

**Impact and detection.** At synthetic prices of $2, $3 and $6 per million embedding, input and output tokens respectively, two successful answers cost an estimated $0.00362 and $0.03062.

**Cause and recovery.** Input grew from 1,000 to 10,000 tokens. Embedding and output remained 10 and 100. The difference is 9,000 × $3 / 1,000,000 = $0.027. Restore the smaller context and compare citation quality before adopting the change.

**Prevention.** Compare per-request token counts with request volume. Verify prices against the configured provider, reconcile estimates with billing and investigate missing usage separately.
