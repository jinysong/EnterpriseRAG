# Why is localhost port 8080 unreachable for my running container?

## Symptoms

The app listens on port 80 inside the container.

## Diagnosis

```sh
docker port web 80/tcp
```

A local mapping should include 127.0.0.1:8080. Empty output indicates no published binding for that port.

## Resolution

Set the Compose port mapping to `127.0.0.1:8080:80` and recreate the service. Verify with curl.

## Escalation

The mapping exists and the app listens on all container interfaces but requests still fail.
