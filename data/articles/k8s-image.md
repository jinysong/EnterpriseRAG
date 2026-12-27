# Why does Kubernetes show ImagePullBackOff?

## Symptoms

A new pod never starts its container.

## Diagnosis

```sh
kubectl describe pod api-0
```

Inspect Events. A missing manifest suggests a bad image reference. Unauthorized indicates registry access trouble.

## Resolution

Correct the tag or reference an approved pull secret in the pod namespace. Check for a successful pull event.

## Escalation

A known good image fails across nodes. Provide registry host and event messages without tokens.
