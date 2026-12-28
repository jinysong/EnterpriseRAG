# Why does df show a full disk after deleting a large log?

## Symptoms

The apparent directory size falls but filesystem usage remains high. The process that wrote the file is still running. Creating more logs risks filling the remaining space.

## Diagnosis

```sh
df -h /var/log
findmnt -T /var/log
lsof +L1
```

Match large unlinked files in lsof to the filesystem reported by df. A process can hold a deleted inode open until it closes the last descriptor. Restricted accounts may see only part of the process list. Compare the device and size before attributing the gap.

## Resolution

Use the application's documented log-reopen operation or arrange a controlled service restart. Check that the descriptor disappears and df reports recovered space. Confirm the replacement log receives new entries.

## Escalation

Escalate if the gap persists without visible deleted files. Provide mount information and ask the storage team to check snapshots and reserved space.
