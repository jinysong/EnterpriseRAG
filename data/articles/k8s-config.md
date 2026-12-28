# Why does a Kubernetes pod still use an old ConfigMap value?

## Symptoms

The ConfigMap was updated but the running application reports the previous setting. Different replicas can temporarily disagree after a configuration change.

## Diagnosis

```sh
kubectl get configmap api-settings -o custom-columns=NAME:.metadata.name,VERSION:.metadata.resourceVersion
kubectl get pods -l app=api -o wide
```

Inspect how the workload consumes the key. Environment variables are populated at container creation. Mounted files can update asynchronously, but a subPath mount does not receive ordinary ConfigMap refreshes. The process may also cache a file it read at startup.

## Resolution

Use the workload's supported reload mechanism for refreshed files. For startup-only settings, coordinate a rolling replacement. Verify the effective non-sensitive setting on every replica and compare their creation times.

## Escalation

Escalate if fresh replicas still use the old setting. Include namespace, key name, resource version, mount method and deployment revision.
