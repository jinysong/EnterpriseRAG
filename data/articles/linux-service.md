# Why did my systemd service fail after editing its unit?

## Symptoms

The service fails immediately after a unit change.

## Diagnosis

```sh
systemctl status api
journalctl -u api -n 30
```

A 203/EXEC status points to a failure executing the configured program. Check its path and interpreter.

## Resolution

Correct the executable path if wrong, reload systemd and restart during the change window. Confirm active status.

## Escalation

The executable works as the service user but fails under systemd.
