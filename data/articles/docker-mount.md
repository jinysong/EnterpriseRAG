# Why does a Docker bind mount hide files shipped in my image?

## Symptoms

A configuration directory contains files during image build but appears empty after Compose starts. Rebuilding the same image makes no difference.

## Diagnosis

```sh
docker inspect -f '{{range .Mounts}}{{println .Type .Source .Destination}}{{end}}' web
docker compose ps
```

Match the application's missing path to each mount destination. A directory mount obscures image content below that path. Check the actual host source directory and how the Compose file resolves relative paths. A named volume requires a different investigation from a host bind.

## Resolution

Correct the source path or narrow the mount to the intended configuration file. Recreate only the affected service after checking for data in its writable layer. Verify an expected file and test a configuration reload.

## Escalation

Escalate if the path is correct but file reads still fail. Provide mount type, destination, ownership and the runtime file-sharing settings.
