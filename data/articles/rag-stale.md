# Why does the knowledge base still return obsolete troubleshooting advice?

## Symptoms

An article was corrected on disk but the assistant still recommends the old workaround. A previous answer, search result and source file may each refer to a different point in time.

## Diagnosis

Compare the filename, heading, revision and passage returned by /search with the edited Markdown. Check the last seed output for that exact filename.

An edit on disk is invisible until uploaded. A rename creates a second document because the source name identifies it. An unchanged result can mean the uploader read another checkout. If search is current but the answer is old, inspect which passages the answer actually used.

## Resolution

Upload the corrected file under the intended stable source name. Confirm the revision advances, the old passage disappears and a fresh query cites the correction. Arrange reviewed cleanup for renamed duplicates because the seeder does not remove absent files.

## Escalation

Escalate if a successful update still retrieves the same obsolete text. Provide old and new revision IDs, source paths and upload status.
