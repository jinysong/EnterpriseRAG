# Why is a Kubernetes persistent volume claim stuck Pending?

## Symptoms

A stateful workload cannot start and its claim has no bound volume. New claims may fail while older pods continue using previously provisioned storage.

## Diagnosis

```sh
kubectl describe pvc data-api-0
kubectl get storageclass
kubectl describe pod api-0
```

Inspect the storage class and binding mode. WaitForFirstConsumer can delay provisioning until a pod is schedulable. Compare claim events with zone constraints, access mode and storage quota. Repeated provisioning failures require a different response from an expected wait.

## Resolution

Fix incompatible scheduling constraints or use an approved storage class that supports the requested mode. Preserve existing claims. Verify the claim becomes Bound and the pod mounts the intended volume before running a workload check.

## Escalation

Escalate if the provisioner repeatedly fails or an existing volume is involved. Supply claim UID, storage class, topology and recent events.
