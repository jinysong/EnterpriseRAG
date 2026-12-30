# Slow exports crossing a deadline

## Triage

**Trigger** · 504 upstream timed out reading response header

Align gateway cutoff with job completion timestamps. Check queue time separately from database execution before adjusting budgets.

1. If jobs wait for a free worker, consider how a previous responder limited concurrent exports and restored worker capacity.
2. If report query dominates elapsed time, review how the team reverted the expensive query change.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Submit one small and one representative export. Check completion time and duplicate jobs.

**Escalation** · Send the reporting team the timestamps, observed signal, branch tested and result. See `net-504.md` for the diagnostic procedure.
