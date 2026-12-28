# Why did a retried API request create a duplicate order?

## Symptoms

A client timed out before receiving confirmation, then the retry caused a second record. Logs show two request IDs for a single business action. A timeout leaves the original outcome uncertain.

## Diagnosis

Compare the business reference, timestamps, idempotency key and response history of the two attempts. Use a read-only status lookup before initiating another write.

Determine whether the first request committed before the connection dropped. Check whether a retry regenerated its key or crossed a deduplication retention window. Trace queue redelivery as well as HTTP retries. Different request IDs can belong to the same logical action.

## Resolution

Pause automatic replay of ambiguous writes. Reconcile existing records with the transaction owner. Reuse a stable idempotency key where supported and verify in a test environment that replay returns the same result without another record.

## Escalation

Escalate if there are financial or irreversible effects. Provide redacted operation references, timing, retry count and reconciliation status.
