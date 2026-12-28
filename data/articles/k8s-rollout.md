# Why did a Kubernetes deployment exceed its progress deadline?

## Symptoms

A rollout stalls with a mixture of old and new replicas. The deployment reports ProgressDeadlineExceeded while some requests are still served by the older version.

## Diagnosis

```sh
kubectl rollout status deployment/api --timeout=10s
kubectl describe deployment api
kubectl get replicasets
```

Compare desired, updated, available and unavailable replicas. Find the first new replica that failed to become available and inspect its events. Image fetch, resource limits and readiness errors require different fixes. A deadline event by itself does not identify the failing component.

## Resolution

For a stalled Kubernetes Deployment, correct the image reference or failing readiness probe identified in the new ReplicaSet. If reverting to the previous revision, first verify database compatibility. Watch `kubectl rollout status deployment/api` until the new pods become available. Compare the desired replica count with available replicas and send a test request through the Service.

## Escalation

Escalate if capacity is falling or old and new versions cannot coexist. Provide revision numbers, replica counts and the earliest failing event.
