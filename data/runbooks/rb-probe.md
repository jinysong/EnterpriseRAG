# No ready replicas

## Triage

**Trigger** · readiness probe failed HTTP 503

Compare events, readiness path and startup logs. Check the health of the dependency named in the application response.

1. If probe checks an obsolete route, consider how a previous responder restored the correct probe path.
2. If application waits on unavailable storage, review how the team restored storage connectivity.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Observe consecutive probe successes and confirm the EndpointSlice contains a ready address.

**Escalation** · Send the workload owner the timestamps, observed signal, branch tested and result. See `k8s-probe.md` for the diagnostic procedure.
