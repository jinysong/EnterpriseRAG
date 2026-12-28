# Why is a Kubernetes pod Running but never Ready?

## Symptoms

The container process remains alive with zero restarts. Kubernetes keeps the pod out of normal Service traffic while readiness events repeatedly report an HTTP failure or timeout.

## Diagnosis

```sh
kubectl describe pod api-0
kubectl logs api-0 -c api --tail=60
```

Compare the probe path, scheme and port with the listener. A 404 suggests a route mismatch. A 503 can indicate that a dependency is unavailable. A timeout during warm-up calls for a measured startup timeline. Readiness failure alone does not restart the container.

## Resolution

Correct the route or restore the dependency that readiness checks. Use a startup probe when initialization legitimately takes longer. Observe consecutive successful checks and confirm the pod receives requests through its Service.

## Escalation

Escalate if the endpoint responds internally while the node probe consistently fails. Include event timestamps, probe parameters and bind address.
