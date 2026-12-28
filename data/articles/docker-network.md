# Why does localhost fail between Docker Compose services?

## Symptoms

A web container cannot connect to PostgreSQL at localhost even though the host can reach the published database port. The database container reports healthy.

## Diagnosis

```sh
docker compose ps
docker compose exec web getent hosts db
docker compose port db 5432
```

Run the lookup inside the client container if it includes getent. Localhost there refers to the web container. A successful lookup confirms service discovery. A failed lookup suggests different networks or a wrong service name. Host port publication only explains access from the host.

## Resolution

For services sharing a Compose network, configure the application to use db and the internal port 5432. Apply the configuration to the web service and verify a database-backed request from the original client.

## Escalation

Escalate if service discovery succeeds but the database still rejects traffic. Include the network names, connection error class and destination port without credentials.
