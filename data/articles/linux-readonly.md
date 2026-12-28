# Why did a Linux filesystem suddenly become read-only?

## Symptoms

Writes fail with Read-only file system even for an account that previously wrote successfully. A host storage event or a deliberately read-only container mount can produce the same message.

## Diagnosis

```sh
findmnt -T /var/lib/api -o TARGET,SOURCE,FSTYPE,OPTIONS
journalctl -k -n 60
```

Look for ro in the relevant mount options and correlate the first failure with kernel I/O or filesystem errors. Compare host and container views. A read-only bind mount may be intentional even when the backing filesystem is writable.

## Resolution

For a deployment mismatch, restore the approved writable data path. For kernel storage errors, stop dependent writes and follow the storage recovery procedure. Resume only after the owner verifies filesystem health and a controlled write succeeds.

## Escalation

Escalate if kernel errors recur or data integrity is uncertain. Include device identity, mount options and a timestamped error sample without attempting a forced remount.
