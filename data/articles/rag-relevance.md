# Why does semantic search retrieve the symptom but miss the diagnostic steps?

## Symptoms

An answer repeats a user's problem without explaining how to investigate it. The correct article exists, yet the top-ranked excerpt contains only a short symptoms paragraph.

## Diagnosis

Inspect /search before /ask. Record the five headings, scores and source names in rank order. Compare the expected Diagnosis heading with the selected answer sources.

A question phrased like a symptom may resemble the Symptoms section more closely than a command block. The local selector promotes Diagnosis only within the leading article's retrieved passages. Missing sections, long input truncation or a different leading document can prevent promotion.

## Resolution

Improve the diagnostic section with specific error language and relevant conditions. Reindex the article and evaluate several paraphrases. Check both section rank and the resulting answer to detect regressions in other topics.

## Escalation

Escalate if the correct section ranks consistently but is omitted from the answer. Provide expected heading, top five ranks and answer status.
