# Why does a hostname fail while its IP works?

## Symptoms

The application reports a name resolution error.

## Diagnosis

```sh
getent hosts api.example.test
cat /etc/resolv.conf
```

Use the affected host and actual service name. Compare resolver settings and address results against a working peer.

## Resolution

Restore the approved resolver or VPN configuration and repeat the lookup.

## Escalation

Multiple peers fail for the same record. Include resolver addresses and lookup times.
