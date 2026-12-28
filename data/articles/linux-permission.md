# Why can the service user read a file only as root?

## Symptoms

Startup fails with permission denied on a config file.

Capture the exact path and the account used by the running service. A successful test from an administrator shell can mask a missing group membership or an inaccessible directory higher in the tree.

## Diagnosis

```sh
namei -l /etc/api/config.yml
id api
```

The service needs search permission on every parent directory and read access to the file.

Inspect `getfacl /etc/api/config.yml` when ACL tools are available. Compare the effective permissions with the service identity. A recently added group may appear in the account database while the already running process retains the old groups.

## Resolution

Grant only the required group access. Verify with `sudo -u api test -r /etc/api/config.yml`.

If a group change is required, refresh the service process through the approved rollout mechanism. Confirm startup and a configuration reload. Avoid broad recursive permission changes that expose unrelated files.

## Escalation

Mode bits allow access but the service still fails. Attach relevant access control denials.
