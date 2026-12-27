# Why is a TCP connection refused immediately?

## Symptoms

A client reports connection refused on port 443.

## Diagnosis

```sh
ss -lnt 'sport = :443'
```

Run on the server. An empty list means no local listener. A loopback binding only accepts local traffic.

## Resolution

Restore the expected listener on its approved interface. Retry from the original client.

## Escalation

The listener is correct but remote requests still receive a rejection.
