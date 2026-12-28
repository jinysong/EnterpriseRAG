# Why does an EnterpriseRAG citation link return 404 after reindexing?

## Symptoms

A source link in a saved answer worked yesterday but now returns Passage unavailable or superseded. Other sources still open and the application reports healthy.

## Diagnosis

Repeat the original question through /search. Compare the new chunk ID and revision with the saved URL. Check whether the filename or embedding provider changed.

Reindexing replaces the old chunk rows and retains revision metadata. A previous link points to a specific removed chunk. If the same active ID works on one server but fails on another, compare their database targets and API base URLs.

## Resolution

Open the current source and verify the advice again before reusing it. Keep the revision label with incident notes. Historical citation requirements need archived content because metadata alone cannot reconstruct the old body.

## Escalation

Escalate if a freshly returned link fails immediately without another upload. Include chunk ID, revision, request time and serving instance.
