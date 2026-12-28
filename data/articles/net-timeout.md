# Why does a TCP connection time out instead of being refused?

## Symptoms

A client waits for the connect timeout and receives no HTTP status. A second client on a different network can sometimes access the same service.

## Diagnosis

```sh
getent ahosts api.example.test
curl -sS -o /dev/null --connect-timeout 5 --max-time 12 -w 'dns=%{time_namelookup} connected=%{time_connect} first_byte=%{time_starttransfer}' https://api.example.test/
```

Use a known health URL on the intended service. Compare name lookup, TCP connection and first byte timings with the working client. A completed connection followed by a slow first byte points beyond simple TCP reachability. Check whether the two clients use different proxies.

## Resolution

Correct the approved routing or proxy configuration identified by the comparison. Retest from the failing network with the same hostname and port. Confirm connect latency stays stable across repeated checks.

## Escalation

Escalate if only one source network times out after DNS succeeds. Provide timestamps, destination, expected route and connection phase.
