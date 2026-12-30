# Intermittent upstream failures

## Triage

**Trigger** · 502 upstream prematurely closed connection

Compare proxy request IDs with backend restarts and segment by destination. Check whether failures follow one instance or every route.

1. If one node fails after deployment, consider how a previous responder drained the affected instance and restored its last working build.
2. If all upstreams reject TLS, review how the team restored the expected upstream scheme.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Confirm successful responses through each backend and compare gateway errors with the pre-release rate.

**Escalation** · Send the edge operations the timestamps, observed signal, branch tested and result. See `net-502.md` for the diagnostic procedure.
