# How do I see logs from the previous Kubernetes container crash?

## Symptoms

A pod shows CrashLoopBackOff.

## Diagnosis

```sh
kubectl logs api-0 -c api --previous --tail=50
kubectl describe pod api-0
```

Compare the previous error with Last State and probe events. Backoff describes delayed retries.

## Resolution

If logs identify a missing config key, restore it in the workload configuration and verify readiness after rollout.

## Escalation

Restarts persist across revisions. Include events and redacted previous logs.
