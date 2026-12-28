# How do I see logs from the previous Kubernetes container crash?

## Symptoms

A pod shows CrashLoopBackOff.

A pod can show Running between repeated crashes. Note the namespace, pod UID, container name and restart count. A multi-container pod may have one healthy sidecar while its application repeatedly exits.

## Diagnosis

```sh
kubectl logs api-0 -c api --previous --tail=50
kubectl describe pod api-0
```

Compare the previous error with Last State and probe events. Backoff describes delayed retries.

Use `kubectl get pod api-0 -o wide` to confirm the pod still exists. Previous logs belong to the preceding container instance in that pod. If a rollout replaced the pod, use centralized logs filtered by its old UID. Compare probe failure times with the application shutdown message.

## Resolution

If logs identify a missing config key, restore it in the workload configuration and verify readiness after rollout.

If a startup probe is failing, measure cold-start duration before adjusting its budget. Watch the restart count across several probe periods and verify the application becomes Ready. Preserve the previous logs before a replacement removes them.

## Escalation

Restarts persist across revisions. Include events and redacted previous logs.
