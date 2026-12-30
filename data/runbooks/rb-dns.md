# Service discovery during cutover

## Triage

**Trigger** · lookup returned retired endpoint

Collect A and AAAA responses and remaining TTLs from both affected and healthy clients. Compare those with actual socket peers.

1. If fresh lookups still show the prior address, consider how a previous responder corrected the stale DNS view and waited for expiry.
2. If lookups are current but sockets point to the old node, review how the team recycled the persistent client connections.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Verify fresh and pooled requests both reach the new destination across two resolver paths.

**Escalation** · Send the network operations the timestamps, observed signal, branch tested and result. See `net-dns-cache.md` for the diagnostic procedure.
