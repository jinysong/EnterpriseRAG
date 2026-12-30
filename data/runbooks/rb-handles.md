# Descriptor pressure

## Triage

**Trigger** · EMFILE too many open files

Measure file descriptors on the live process across a load cycle. Compare to its effective soft limit and classify socket versus file growth.

1. If sockets accumulate after requests end, consider how a previous responder patched the missing client cleanup.
2. If normal peak demand exceeds the configured limit, review how the team bounded concurrency to fit the measured descriptor budget.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Verify a second load cycle leaves a stable idle count and no failed accepts.

**Escalation** · Send the runtime team the timestamps, observed signal, branch tested and result. See `linux-files.md` for the diagnostic procedure.
