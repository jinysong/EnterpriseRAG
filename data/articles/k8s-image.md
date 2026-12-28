# Why does Kubernetes show ImagePullBackOff?

## Symptoms

A new pod never starts its container.

Record the exact image reference, registry hostname, namespace and node. A rollout may succeed on nodes with cached layers while clean nodes fail to fetch the same image.

## Diagnosis

```sh
kubectl describe pod api-0
```

Inspect Events. A missing manifest suggests a bad image reference. Unauthorized indicates registry access trouble.

Run `kubectl get pod api-0 -o jsonpath='{.spec.containers[*].image}'`. Compare the resolved image tag with the published artifact. A transport timeout or a certificate error suggests a different path from an authorization denial. Check whether other releases can pull from the same registry.

## Resolution

Correct the tag or reference an approved pull secret in the pod namespace. Check for a successful pull event.

Verify the new pod runs the expected digest and reaches Ready. If using a private registry, confirm the intended service account references the pull secret in the correct namespace without printing credential contents.

## Escalation

A known good image fails across nodes. Provide registry host and event messages without tokens.
