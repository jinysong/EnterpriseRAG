# Hosted model latency

## Triage

**Trigger** · model request timed out HTTP 504

Compare readiness with embedding-only search and an answerable chat request. Use timestamps to distinguish provider time from gateway waiting.

1. If embedding requests also time out, consider how a previous responder restored the provider network path.
2. If only long generations exceed the deadline, review how the team reduced excessive context and aligned request budgets.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Retry a small supported question and verify both its citation and end-to-end elapsed time.

**Escalation** · Send the model operations the timestamps, observed signal, branch tested and result. See `rag-timeout.md` for the diagnostic procedure.
