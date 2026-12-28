# Why did my systemd service fail after editing its unit?

## Symptoms

The service fails immediately after a unit change.

Compare the first failure timestamp to the unit edit. A unit that works in an interactive shell may depend on a different working directory, executable search path or environment.

## Diagnosis

```sh
systemctl status api
journalctl -u api -n 30
```

A 203/EXEC status points to a failure executing the configured program. Check its path and interpreter.

Check `systemctl show api -p User -p WorkingDirectory -p FragmentPath`. Inspect the deployed script's first line for a valid interpreter or accidental carriage returns. An application exit with its own error code means execution started and the investigation should move to application logs.

## Resolution

Correct the executable path if wrong, reload systemd and restart during the change window. Confirm active status.

Retain the previous working unit so the release can be reverted if the service fails its health check. Confirm the process remains active beyond the restart delay and serves a real request under the configured identity.

## Escalation

The executable works as the service user but fails under systemd.
