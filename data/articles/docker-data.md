# Where did my Docker volume data go after renaming the Compose project?

## Symptoms

A database starts with an empty schema after a folder rename. The team expected the old records to survive container recreation. Stop further application writes while locating the data.

## Diagnosis

```sh
docker compose ls -a
docker volume ls
docker inspect -f '{{range .Mounts}}{{println .Name .Destination}}{{end}}' db
```

Use the actual container name from Docker. Compare the attached volume with earlier project prefixes. Compose can create a fresh volume for a new project name. Also confirm the active Docker context points to the original runtime before declaring data loss.

## Resolution

Have the storage owner confirm the original volume and backup. Restore the intended project name or explicit volume reference with the old database stopped. Check representative record counts and timestamps before accepting writes.

## Escalation

Escalate if both volumes have received writes or the original volume is missing. Preserve both states and share volume names, project names and last known good time.
