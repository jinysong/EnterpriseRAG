# Why is a running Docker container marked unhealthy?

## Symptoms

The main process stays up and the web page loads from the host. Compose nevertheless blocks a dependent service while waiting for a successful health check.

## Diagnosis

```sh
docker inspect -f '{{.State.Health.Status}}' web
docker inspect -f '{{range .State.Health.Log}}{{println .End .ExitCode}}{{end}}' web
```

Check the health command in the service definition. It runs inside the container, where the host port and installed utilities may differ. Compare the last result with startup duration. A missing curl executable can fail every check even when HTTP works.

## Resolution

Use a probe available in the image against the correct internal port and route. Budget for measured startup time. Recreate the service with the revised definition and observe multiple successful checks plus dependent startup.

## Escalation

Escalate if the identical probe works manually but fails on schedule. Provide exit codes, timestamps, configured timeout and runtime user.
