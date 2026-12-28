# Why is Linux load average high when CPU is mostly idle?

## Symptoms

The host feels slow, yet CPU utilization stays modest. The load average rose during a storage operation or a network filesystem interruption.

## Diagnosis

```sh
uptime
vmstat 1 5
ps -eo state,pid,comm,wchan:24
```

Compare runnable tasks with blocked tasks. Processes in uninterruptible sleep can contribute to Linux load while waiting for I/O. A high blocked count and recurring D states point toward a shared dependency. Check storage latency over the same interval.

## Resolution

Pause optional batch I/O using the job scheduler if contention is confirmed. Work with the storage owner to restore a slow mount. Verify blocked queues drain and application latency improves before relying on the lagging load average.

## Escalation

Escalate if many unrelated processes block on the same device or mount. Capture timestamps, affected mount and representative wait channels.
