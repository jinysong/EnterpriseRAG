# Image pull incident

## Triage

**Trigger** · ErrImagePull ImagePullBackOff

Read pod events and the exact image reference. Compare an uncached node with a healthy peer and review registry reachability.

1. If manifest unknown for deployed tag, consider how a previous responder corrected the release digest.
2. If registry denies the pull, review how the team restored the approved image pull secret reference.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Verify a fresh pod pulls the expected digest and reaches Ready.

**Escalation** · Send the container platform the timestamps, observed signal, branch tested and result. See `k8s-image.md` for the diagnostic procedure.
