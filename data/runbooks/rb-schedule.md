# Unschedulable workload

## Triage

**Trigger** · FailedScheduling Insufficient cpu

Check the assigned node field and review scheduling events. Compare requested CPU against unreserved capacity on each eligible node.

1. If no eligible node has sufficient headroom, consider how a previous responder provisioned capacity in the eligible node group.
2. If an obsolete selector excludes available nodes, review how the team corrected the workload selector.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Confirm node assignment, container startup and sufficient capacity for neighboring workloads.

**Escalation** · Send the cluster operations the timestamps, observed signal, branch tested and result. See `k8s-pending.md` for the diagnostic procedure.
