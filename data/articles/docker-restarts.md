# Why does my Docker container keep restarting?

## Symptoms

The restart count rises after deployment.

Record whether the count increases while idle or only under load. Compare startup timestamps with the release time. A container stuck in a loop may briefly appear healthy between attempts.

## Diagnosis

```sh
docker inspect -f '{{.RestartCount}} {{.State.ExitCode}} {{.State.OOMKilled}}' api
docker logs --tail 50 api
```

Match the last exit time to the startup error. Exit 137 alone cannot establish an out-of-memory kill. Check the OOM flag and host memory events.

What exit code, OOM flag and redacted startup logs do you see?

Inspect the restart policy and last finish time with `docker inspect -f '{{.HostConfig.RestartPolicy.Name}} {{.State.FinishedAt}}' api`. A zero exit with an always-restart policy can indicate a batch job that completed normally. A nonzero exit beside a missing configuration message points to startup validation.

## Resolution

Correct the reported startup setting or investigate confirmed memory pressure. Redeploy and watch the count through two startup cycles.

For a one-shot task, have the deployment owner confirm its intended lifecycle before changing the policy. Verify the main process stays up under a representative request and compare restart counts before and after the request.

## Escalation

The process dies without an error. Include the image digest, timestamps and redacted logs.
