# Why does my Docker container keep restarting?

## Symptoms

The restart count rises after deployment.

## Diagnosis

```sh
docker inspect -f '{{.RestartCount}} {{.State.ExitCode}} {{.State.OOMKilled}}' api
docker logs --tail 50 api
```

Match the last exit time to the startup error. Exit 137 alone cannot establish an out-of-memory kill. Check the OOM flag and host memory events.

What exit code, OOM flag and redacted startup logs do you see?

## Resolution

Correct the reported startup setting or investigate confirmed memory pressure. Redeploy and watch the count through two startup cycles.

## Escalation

The process dies without an error. Include the image digest, timestamps and redacted logs.
