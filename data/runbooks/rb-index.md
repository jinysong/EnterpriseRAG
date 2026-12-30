# Empty knowledge search

## Triage

**Trigger** · search returned zero candidates

Compare active embedding model and indexed row counts with the uploader results. Check readiness independently of article counts.

1. If no indexed chunks exist, consider how a previous responder seeded the reviewed Markdown corpus.
2. If stored model differs from current model, review how the team reindexed the documents under the selected provider.

Confirm the matching condition before applying a change. Record the affected scope and preserve a rollback path.

**Recovery check** · Search a known title and verify its expected source revision and passage text.

**Escalation** · Send the retrieval team the timestamps, observed signal, branch tested and result. See `rag-empty.md` for the diagnostic procedure.
