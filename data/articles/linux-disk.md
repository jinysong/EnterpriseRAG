# Why do writes fail with free disk space left?

## Symptoms

Creating files returns No space left on device.

Record the exact directory that rejects writes. A successful write under a home directory says little about a separately mounted log directory. Note whether the failure affects large writes or even creation of an empty file.

## Diagnosis

```sh
df -h /var
df -i /var
```

Free blocks alongside zero free inodes indicate exhaustion of file entries.

Use `findmnt -T /var` to identify the backing filesystem. If both counters have room, compare the affected account's quota with its actual usage. A host and a container can report different space because their writable layers differ.

## Resolution

Apply the approved retention policy to excess small files. Recheck inode availability and retry a write.

Identify which process creates small files and set a bounded retention window with the workload owner. Verify the file count stabilizes across a complete housekeeping interval. Preserve audit records and avoid deleting active database files.

## Escalation

Inodes refill quickly or ownership of the files is unknown.
