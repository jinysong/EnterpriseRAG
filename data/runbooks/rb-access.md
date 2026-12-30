# Resource access regression

## Triage

**Trigger** · HTTP 403 operation denied

Correlate the request ID with authorization records. Compare workspace membership and effective principal against a known permitted read.

1. If wrong workspace selected, consider how a previous responder selected the assigned workspace.
2. If service identity lacks an approved entitlement, review how the team had the resource owner restore the scoped entitlement.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Confirm the intended operation succeeds and an unrelated restricted action remains denied.

**Escalation** · Send the resource owner the timestamps, observed signal, branch tested and result. See `api-403.md` for the diagnostic procedure.
