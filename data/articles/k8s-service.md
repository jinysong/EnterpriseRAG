# Why does a Kubernetes Service have no ready endpoints?

## Symptoms

Clients can resolve the Service name but cannot reach the API after a label change. Individual pods appear to be running and the Service still has a cluster IP.

## Diagnosis

```sh
kubectl describe service api
kubectl get pods --show-labels
kubectl get endpointslices -l kubernetes.io/service-name=api -o yaml
```

Use the same namespace for all commands. Compare each selector key and value to pod labels. No matching pods suggests selector drift. Matching pods with ready set to false point to a readiness failure. With healthy addresses, check whether targetPort matches the application's listener.

## Resolution

Correct the intended selector or restore readiness in the workload manifest. Verify eligible addresses appear in the EndpointSlice and test the Service from a client in the same namespace.

## Escalation

Escalate if ready addresses and the correct target port exist but calls still fail. Include namespace, selector, port mapping and a redacted slice summary.
