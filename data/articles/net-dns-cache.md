# Why does one client still resolve an old IP after a DNS change?

## Symptoms

A migrated service works from new sessions while an older client continues reaching the previous backend. Answers may also vary between corporate and public networks.

## Diagnosis

```sh
dig api.example.test A
dig api.example.test AAAA
getent ahosts api.example.test
```

Compare the returned address families and remaining TTL with the planned cutover. Check local host overrides and application DNS caching. An already open connection can keep using an old address even after fresh lookups return the new target.

## Resolution

Correct inconsistent records or local overrides through the owning team. Allow the prior TTL to expire and recycle persistent connections through the supported client lifecycle. Verify fresh requests reach the new backend.

## Escalation

Escalate if resolvers disagree beyond the old TTL. Record resolver identity, record type, observed addresses and timestamps.
