# Why does Docker COPY report a missing file during build?

## Symptoms

The file exists in the working tree, yet the build fails while computing a checksum for COPY. Local builds may succeed while a Linux CI runner fails.

## Diagnosis

```sh
pwd
git ls-files -- Dockerfile requirements.txt .dockerignore
git status --short
```

Identify the build context from the final build argument. COPY sources are relative to that context. Compare spelling and case with the tracked path. Inspect ignore patterns for excluded directories. A generated file may exist locally without being produced in CI.

## Resolution

Use a context containing the required source or generate the artifact before the build. Narrow only the relevant ignore rule. Run the same build in a clean checkout and verify the expected file reaches the intended stage.

## Escalation

Escalate if a clean checkout still differs from CI. Attach the build context, selected Dockerfile, stage and filtered failing instruction.
