# Why is Linux swapping heavily despite low application CPU?

## Symptoms

Requests stall intermittently, disk activity rises and CPU charts look quiet. A small free-memory number alone is inconclusive because Linux uses spare memory for reclaimable caches.

## Diagnosis

```sh
free -h
vmstat 1 5
ps -eo pid,comm,rss --sort=-rss
```

Use available memory and subsequent vmstat samples. Sustained swap-in and swap-out alongside low available memory suggests pressure. Compare the largest resident processes with the normal baseline. Existing swap usage without current paging may reflect an earlier event.

## Resolution

Reduce a confirmed burst of parallel work or tune the largest cache within the service budget. Check that available memory stabilizes and paging drops during comparable traffic. Verify request latency also recovers.

## Escalation

Escalate if paging persists after normal demand returns. Provide a time series of available memory, swap traffic, workload concurrency and process growth.
