# Burst throttling recovery

## Triage

**Trigger** · HTTP 429 Retry-After=30

Compare first attempts and retries across workers. Identify whether the provider reports an exhausted quota or a temporary rate window.

1. If retries dominate call volume, consider how a previous responder bounded retries and added jitter.
2. If independent workers consume one shared budget, review how the team coordinated request pacing across workers.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Verify useful throughput improves while the retry ratio and queue age fall.

**Escalation** · Send the API platform the timestamps, observed signal, branch tested and result. See `api-429.md` for the diagnostic procedure.
