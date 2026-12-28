# Why is a TCP connection refused immediately?

## Symptoms

A client reports connection refused on port 443.

Write down the hostname, resolved address, destination port and time to failure. Immediate rejection and a long timeout suggest different investigation paths. Check whether the issue started after a port or listener configuration change.

## Diagnosis

A TCP connection refused error means the client received an active rejection. Check for a listening socket on the destination server and port first.

```sh
ss -lnt 'sport = :443'
```

No matching listener can explain the refusal. A listener on 127.0.0.1 accepts only local clients. Compare the client’s resolved IPv4 or IPv6 address with the bound interface. If both match, check for an explicit rejection by a network intermediary.

## Resolution

Restore the expected listener on its approved interface. Retry from the original client.

Retest the application protocol from the affected client and verify the expected backend receives the request. If the connection now opens but TLS fails, investigate the certificate separately before considering recovery complete.

## Escalation

The listener is correct but remote requests still receive a rejection.
