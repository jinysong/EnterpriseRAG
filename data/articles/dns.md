# Why does a hostname fail while its IP works?

## Symptoms

The application reports a name resolution error.

First establish whether the failing name is an internal short name, a fully qualified name or a public record. A short name may resolve only when a search suffix is provided by the corporate network.

## Diagnosis

```sh
getent hosts api.example.test
cat /etc/resolv.conf
```

Use the affected host and actual service name. Compare resolver settings and address results against a working peer.

Compare `getent ahosts api.example.test` with a known working lookup in the same runtime. A timeout suggests an unreachable resolver. A quick negative answer can mean the name is absent from the selected DNS view. Check the container separately if only the application fails.

## Resolution

Restore the approved resolver or VPN configuration and repeat the lookup.

Use the intended fully qualified name where the service supports it. Verify both lookup and a normal application request after the record's cache lifetime. Keep resolver addresses and internal hostnames in approved diagnostic channels.

## Escalation

Multiple peers fail for the same record. Include resolver addresses and lookup times.
