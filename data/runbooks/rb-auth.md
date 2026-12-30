# Expired session triage

## Triage

**Trigger** · HTTP 401 invalid_token

Compare client clocks and intended audience with a recent successful sign-in. Inspect authentication metadata only and keep token values private.

1. If renewal stopped after a client update, consider how a previous responder restored the supported refresh flow.
2. If client targets the wrong environment, review how the team corrected the issuer and environment pairing.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Repeat one permitted read and verify the next automatic renewal succeeds.

**Escalation** · Send the identity operations the timestamps, observed signal, branch tested and result. See `api-401.md` for the diagnostic procedure.
