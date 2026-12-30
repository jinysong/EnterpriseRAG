# File creation failure

## Triage

**Trigger** · ENOSPC no space left on device

Check the exact mounted path using findmnt. Compare df -i with df -h and inspect retention history for that filesystem.

1. If inodes exhausted by tiny spool files, consider how a previous responder applied the approved spool retention policy.
2. If blocks exhausted by an unbounded cache, review how the team bounded cache growth and reclaimed disposable data.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Check available inodes and bytes, then verify creation of a small application artifact.

**Escalation** · Send the storage operations the timestamps, observed signal, branch tested and result. See `linux-disk.md` for the diagnostic procedure.
