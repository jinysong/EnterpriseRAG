# Why does a cron job fail when the script works manually?

## Symptoms

A scheduled export never appears although an interactive run succeeds. The job may start in a different working directory with fewer environment variables and a different interpreter.

## Diagnosis

```sh
crontab -l
systemctl status cron
journalctl -u cron --since today -n 30
```

Check the correct account and scheduler. Some distributions call the service crond. Separate a missing trigger from a triggered command failure by comparing scheduler logs with the expected timezone. Inspect relative paths, shell assumptions and output redirection. Keep crontab contents private.

## Resolution

Set explicit executable and input paths, define the working directory and route errors to a restricted log. Confirm the next scheduled run produces one fresh artifact with the expected owner and timestamp.

## Escalation

Escalate if the scheduler records execution but no output or exit status. Share the schedule, timezone, account and sanitized stderr.
