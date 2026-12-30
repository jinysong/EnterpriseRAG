# Immediate service rejection

## Triage

**Trigger** · connect ECONNREFUSED port 443

Identify whether rejection occurs before TLS. Compare resolved addresses with the listening interfaces on the target host.

1. If no listener after restart, consider how a previous responder restored the failed service unit.
2. If only loopback is listening, review how the team corrected the binding to the intended private interface.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Connect from the original client and verify the expected service logs the request.

**Escalation** · Send the service owner the timestamps, observed signal, branch tested and result. See `tcp.md` for the diagnostic procedure.
