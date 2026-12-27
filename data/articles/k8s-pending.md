# Why is my pod Pending with insufficient CPU?

## Symptoms

The scheduler cannot assign a node.

## Diagnosis

```sh
kubectl describe pod worker-0
kubectl describe nodes
```

Compare the CPU request with unallocated capacity on eligible nodes. Low live usage can coexist with fully reserved CPU.

## Resolution

Review requests against measured demand or provision capacity. Verify that the pod receives a node.

## Escalation

Capacity appears adequate. Include scheduler events, node selectors and taints.
