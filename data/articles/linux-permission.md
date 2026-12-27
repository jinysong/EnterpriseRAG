# Why can the service user read a file only as root?

## Symptoms

Startup fails with permission denied on a config file.

## Diagnosis

```sh
namei -l /etc/api/config.yml
id api
```

The service needs search permission on every parent directory and read access to the file.

## Resolution

Grant only the required group access. Verify with `sudo -u api test -r /etc/api/config.yml`.

## Escalation

Mode bits allow access but the service still fails. Attach relevant access control denials.
