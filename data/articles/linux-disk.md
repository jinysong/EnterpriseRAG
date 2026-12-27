# Why do writes fail with free disk space left?

## Symptoms

Creating files returns No space left on device.

## Diagnosis

```sh
df -h /var
df -i /var
```

Free blocks alongside zero free inodes indicate exhaustion of file entries.

## Resolution

Apply the approved retention policy to excess small files. Recheck inode availability and retry a write.

## Escalation

Inodes refill quickly or ownership of the files is unknown.
