# Why does an internal API fail only when the corporate proxy is enabled?

## Symptoms

A service that resolves internally returns a proxy-generated error or 407 while public endpoints work. An interactive shell may use a different proxy configuration from a background worker.

## Diagnosis

```sh
curl -sS -I --max-time 8 https://api.example.test/health
getent hosts api.example.test
```

Inspect the affected client's proxy selection locally. Compare the hostname and port against the organization's approved internal routing list. Different clients can interpret suffix exclusions differently. A 407 comes from proxy authentication. Never paste raw proxy URLs containing passwords.

## Resolution

Apply the approved proxy authentication or routing configuration to the actual service runtime. Reload the client and check both the internal endpoint and a normal proxied request using the same service identity.

## Escalation

Escalate if the client selects the expected route but the intermediary still rejects it. Share the response status, proxy request ID and runtime version.
