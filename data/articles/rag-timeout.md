# Why does EnterpriseRAG return 504 during a hosted model request?

## Symptoms

The API remains alive, but requests in OpenAI mode time out. Uploads and search require embeddings while an evidence-backed question can also invoke a second model for generation.

## Diagnosis

Compare elapsed time and status for /ready, /search and /ask using the same short question. Review the application's provider error category and sanitized provider request identifiers.

If search also times out, investigate the embedding stage or shared network path. If search succeeds repeatedly and only supported questions fail, isolate generation. A gateway may impose a separate timeout. A clarification can finish without ever calling the generation model.

## Resolution

Reduce unnecessary input and coordinate request budgets with gateway settings. Check provider availability before bounded retries and verify the revision after a timed-out upload. Retest a known question and open its citation.

## Escalation

Escalate if timeouts recur with small payloads. Supply model name, route, elapsed time distribution and sanitized request IDs.
