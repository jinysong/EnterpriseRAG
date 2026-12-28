# Why can Docker CLI not connect to the daemon on macOS?

## Symptoms

The shell reports a missing Docker socket even though the command is installed. A recent switch between Colima profiles or Docker Desktop often changes which engine a terminal targets.

## Diagnosis

```sh
docker context show
docker context ls
colima status --profile enterpriserag
```

Compare the active context with the profile that owns the containers. A stopped VM cannot serve its socket. A running VM with an unexpected endpoint suggests a context mismatch. Check whether a shell override such as DOCKER_HOST is set without sharing its value.

## Resolution

Start the intended profile if stopped. Select its existing context in the affected shell. Check docker info for a Server section, then confirm the expected project appears in docker compose ps before creating anything.

## Escalation

Escalate if the profile is running but its socket still fails. Include context names, runtime version and the exact error with personal paths removed.
