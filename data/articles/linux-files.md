# Why does my Linux service report too many open files?

## Symptoms

Connections begin failing after hours of uptime. A restart appears to help briefly, then the error returns under sustained traffic. The failure can affect sockets as well as ordinary files.

## Diagnosis

```sh
pid=$(systemctl show api -p MainPID --value)
grep 'open files' /proc/$pid/limits
ls -1 /proc/$pid/fd | wc -l
```

Confirm the PID is live and inspect the number of open descriptors. Compare repeated samples with the soft limit. Growth after traffic subsides suggests leaked handles. A shell's ulimit can differ from the service limit.

## Resolution

Fix unclosed streams or unbounded client pools. If normal concurrency requires more descriptors, size the service limit against measured demand. Confirm the count settles after load and new connections remain successful.

## Escalation

Escalate if descriptor counts rise without a workload change. Include PID age, soft limit, rate of growth and a redacted breakdown of descriptor types.
