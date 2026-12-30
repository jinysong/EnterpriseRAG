# Container exit investigation

## Triage

**Trigger** · container exited restart count rising

Correlate the final application message with Docker exit code and OOMKilled. Treat 137 as a clue that requires independent evidence.

1. If OOM flag and host memory events agree, consider how a previous responder reduced work batch size to fit the memory envelope.
2. If startup reports a missing setting, review how the team restored the required configuration key.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Observe two startup intervals and a representative workload with no increase in restart count.

**Escalation** · Send the runtime team the timestamps, observed signal, branch tested and result. See `docker-restarts.md` for the diagnostic procedure.
