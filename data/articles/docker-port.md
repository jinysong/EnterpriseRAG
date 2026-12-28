# Why is localhost port 8080 unreachable for my running container?

## Symptoms

The app listens on port 80 inside the container.

Determine whether requests fail from the host, a sibling container or a remote workstation. Each caller has a different loopback interface. A port published only on host loopback should be unreachable from a remote client.

## Diagnosis

```sh
docker port web 80/tcp
```

A local mapping should include 127.0.0.1:8080. Empty output indicates no published binding for that port.

Run `curl -i --max-time 5 http://127.0.0.1:8080/` on the Docker host. An HTTP 404 still shows that a server answered. Compare its headers with the expected app and check the web process binding inside the container. A listener bound only to container loopback cannot receive forwarded traffic.

## Resolution

Set the Compose port mapping to `127.0.0.1:8080:80` and recreate the service. Verify with curl.

For a sibling service on the same Compose network, use the service DNS name and internal port. Confirm the original client now reaches the intended route and verify the mapping remains limited to the intended interface.

## Escalation

The mapping exists and the app listens on all container interfaces but requests still fail.
