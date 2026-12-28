# Why is my pod Pending with insufficient CPU?

## Symptoms

The scheduler cannot assign a node.

Determine whether the pod has been assigned a node. Pending also covers some container setup delays after assignment. Scheduler resource events are relevant when the node name is empty.

## Diagnosis

```sh
kubectl describe pod worker-0
kubectl describe nodes
```

Compare the CPU request with unallocated capacity on eligible nodes. Low live usage can coexist with fully reserved CPU.

Read the entire FailedScheduling event. Different nodes can be excluded for different reasons, including insufficient CPU, affinity or an untolerated taint. A request must fit on a single eligible node even when combined cluster headroom looks sufficient.

## Resolution

Review requests against measured demand or provision capacity. Verify that the pod receives a node.

Check whether an autoscaler has requested new capacity and whether its node group can satisfy the workload constraints. Confirm the scheduled pod starts and the new reservation leaves the intended headroom for other workloads.

## Escalation

Capacity appears adequate. Include scheduler events, node selectors and taints.
