# EnterpriseRAG

**Investigate an incident, inspect the evidence, and verify the advice.**

A Docker container restarts after a release. The last exit code is 137. Should you increase its memory limit? The [restart guide](data/articles/docker-restarts.md#diagnosis) explains why that number alone is inconclusive and which logs and container state to collect first.

EnterpriseRAG turns Markdown runbooks into searchable evidence. You can inspect the five nearest passages independently of the answer, open each cited passage, and verify that updating a guide removes stale advice.

**Step 6 · Reproducible release and recovery** — Next.js, TypeScript, Tailwind CSS, FastAPI, PostgreSQL 17, pgvector with 50 troubleshooting articles, 20 runbooks and 100 synthetic tickets. Local mode uses real semantic embeddings and returns verbatim excerpts. Optional OpenAI mode generates answers with validated source IDs. The local demo needs no API key.

[Quick start](#quick-start) · [Workspace](#support-workspace) · [API](#api) · [How-it-works](#how-it-works) · [Tests](#tests-and-evaluation) · [Regression case study](#retrieval-regressions) · [Operations](#operations)

## Try the demo

[Watch the 21-second walkthrough](docs/demo.webm) · [Read eight incident reports](docs/incidents.md) · [Deploy or roll back](docs/deployment.md) · [Review decisions and measurements](docs/decisions.md)

1. Ask **Why is my Docker container restarting continuously?** Open a citation and compare the diagnosis with the symptoms.
2. Ask **Which manager can approve a Kubernetes production deployment?** The assistant should ask for the current policy.
3. Open **Operations** as an administrator or engineer. Compare the two requests and inspect the stage timings, decision, candidate scores and cited chunks. For an isolated failure, follow [the incident drills](docs/incidents.md).

Successful main builds produce a checksummed source archive in [GitHub Actions](https://github.com/jinysong/EnterpriseRAG/actions/workflows/foundation.yml). The release targets a private single-host demonstration. The AWS procedure is documented and has not been deployed.

## Retrieval quality and ticket investigation

[Read the experiment report](evaluations/REPORT.md) for the measured comparison, per-question misses and reproduction commands. The Step 4 baseline retrieved all 16 expected diagnosis sections and cited 15. It asked for clarification on three of four unsupported cases. Step 5B corrects the fourth case and preserves the original experiment for comparison.

Open [Ticket investigation](http://127.0.0.1:3000/tickets) or choose **Investigate** beneath a chat answer to carry over its question, request ID and source labels. Try `SQLSTATE 53300`, compare the synthetic logs, and enter observed evidence, attempted fixes and outstanding questions. **Draft escalation** creates an editable local summary. It separates historical examples from actions taken on the current incident. Review and copy it manually. No external message is sent.

The [ticket collection](data/support-tickets/synthetic.json) contains five synthetic variations for each of 20 incident families. A local BM25 keyword search matches symptoms and evidence against these examples separately from the indexed runbooks. The escalation form uses a template and does not persist a ticket or send it to a model.

## Quick start

Use Node.js 24 with npm, Python 3.12–3.14, uv, Docker with Compose and a POSIX shell. Run commands from the repository root. The initial installation needs network access for dependencies, container images, tokenizer data and local model weights. Allow extra time on the first upload.

### 1. Prepare the project

```sh
git clone https://github.com/jinysong/EnterpriseRAG.git
cd EnterpriseRAG
uv sync --locked
(umask 077; test -e .env || echo "POSTGRES_PASSWORD=$(openssl rand -hex 24)" > .env)
```

For an existing checkout, skip cloning, keep the current database password and sync the updated lockfile. See [.env.example](.env.example) for options. The API binds to loopback. Use synthetic content in this local demo.

### 2. Start the database and API

If using Colima on macOS, start the Docker runtime with `colima start --profile enterpriserag` first. With standalone Compose use `docker-compose` in place of `docker compose`.

```sh
scripts/release.sh migrate
LIVE_DB=1 uv run --locked python -m pytest -q
uv run --locked python -m backend.admin local admin  # first setup only
uv run --locked uvicorn backend.main:app
```

Empty volumes run all migrations automatically. The repeatable [workspace migration](infrastructure/migrations/002_workspace.sql) also upgrades an existing Step 2 volume without deleting the index. Restart the API after upgrading and leave it running.

### 3. Index the articles and runbooks

In a second terminal at the project root, run the uploader. Enter `local`, `admin` and the password you chose at the hidden prompt. Skip this import for an already indexed corpus.

```sh
uv run --locked python -m backend.seed
```

This calls POST /documents for each Markdown file. The bundled guides currently produce 220 passages across 70 documents. Run the command again to see `unchanged`. An empty database can be ready before the first upload.

### 4. Start the web application

```sh
cd frontend
npm ci
npm run build
npm start
```

Open the [assistant](http://127.0.0.1:3000/) or [knowledge base](http://127.0.0.1:3000/library). Use `npm run dev` instead of build and start while editing. The browser uses relative /api paths. Next.js forwards these requests to FastAPI on 127.0.0.1:8000.

## Step 5A · Workspace access

The [access migration](infrastructure/migrations/003_access.sql) retains the existing `local` index. Run the administrator command once per workspace with a unique password of 12–256 characters. Sign in at `127.0.0.1:3000`. Use **Members** to register accounts, change roles or disable access. A second workspace needs its own initial administrator and import.

| Role | Capabilities within the signed-in workspace |
| --- | --- |
| Viewer | Search permitted documents, open citations, investigate synthetic tickets and manage personal chats |
| Engineer | Viewer capabilities plus upload, replace, reindex and delete permitted content |
| Admin | Engineer capabilities plus member management and minimum role selection in the library |

New documents default to viewer visibility. Set **Minimum role** in the library to restrict a document. Use only synthetic examples because the initial upload is immediately visible. Both ranking queries filter by workspace and minimum role before limiting candidates. Reopening a chat checks its owner's identity and current document access. Deletion or restriction hides the entire affected answer. Old chats without a verified owner stay inaccessible. All workspaces share the same synthetic ticket examples.

Passwords use Argon2. Signed, HTTP-only, SameSite Strict session cookies expire in one hour. Sign-out or membership changes invalidate every session for that account. A restart clears sessions by default. Configure a shared random `RAG_JWT_SECRET` for multiple workers and `RAG_HTTPS=1` behind HTTPS. The `access_events` table records membership and permission changes with request IDs. Direct database tools are trusted local operator utilities.

## Step 5B · When should the assistant answer?

**Which manager can approve a Kubernetes production deployment?** Search finds a Kubernetes Service resolution with cosine similarity 0.74669. The passage explains service behavior. It cannot establish delegated authority. The answer now asks the user to consult the current change-approval policy and returns no citations. Search still shows the match for diagnosis.

1. [Screen the input](backend/guardrails.py). Mask common email addresses, bearer tokens and named credentials before embedding new text or saving a chat. Reject recognized instruction overrides with HTTP 422. The escalation template also masks matching fields.
2. [Inspect the source](backend/ranking.py). Match the filename and content hash against bundled articles and runbooks. Label everything else as an unverified upload. Filter suspicious passages and mask matching values before handing evidence to the answer pipeline.
3. [Decide whether to answer](backend/rag.py). No source in this demo is approved for organizational authority. Recognized approval, contract and internal policy questions return `clarify` with `reason=missing_authority` even at high similarity. Technical questions retain the existing score thresholds. Generated answers still require valid passage IDs.

These English-language rules can miss indirect instructions and unfamiliar credentials or block innocent text. The first detector rejected “Narrow only the relevant ignore rule” in the [Docker build guide](data/articles/docker-build.md). The corrected matcher allows that sentence. [Tests](backend/tests/test_guardrails.py) check every bundled document and a technical rollout question alongside blocked examples. Keep secrets out of uploads. Existing database text and backups are not rewritten.

### Replay the change

Run `uv run --locked python -m evaluations.guardrails` against the clean local 70-document index. The [comparison](evaluations/guardrails.py) verifies the corpus hash and labels against the saved development and holdout experiments. It fails on newly lost expected matches or citations and unsupported questions answered as facts.

| Local guided replay | Expected section in top five | Expected section cited | Correct clarifications |
| --- | ---: | ---: | ---: |
| Article smoke set | 50/50 | 50/50 | 2/2 |
| Development | 23/24 | 19/24 | 6/6 |
| Step 4 holdout baseline | 16/16 | 15/16 | 3/4 |
| Step 5B holdout replay | 16/16 | 15/16 | 4/4 |

The HTTP 504 export question still cites the deadline runbook instead of the labeled gateway diagnosis. The expected section was retrieved. Investigate source selection separately. The approval example informed the fix, so this replay measures regression coverage. A fresh blind set is needed to estimate generalization.

## Step 5C · Trace an answer

Copy the request ID beneath a chat answer. While signed in, open `/api/operations/traces/REQUEST_ID` on the frontend host. Engineers can inspect their own requests. Administrators can investigate across their workspace. A viewer gets 403 and an out-of-scope ID returns 404.

Compare the candidate chunk IDs, revisions and cosine scores with the selected citation IDs and the decision. Check the failed stage before changing a prompt. Stage times are milliseconds. The answer timer includes hosted generation. The total excludes the trace write and network transfer. [Trace collection](backend/observability.py) omits questions, filenames, snippets, headers and credential values. If the database is unavailable, look for the request ID in the API's structured warning log. Pre-authentication errors also stay out of workspace storage.

## Step 5D · Operations dashboard

Open [Operations](http://127.0.0.1:3000/operations) as an engineer or administrator. Refresh to see the last 24 hours of answer, search and indexing POSTs. Select one of the latest 40 events or paste a request ID. Compare the stage bars, HTTP result, source scores and citations. Readiness is checked separately because an outage may prevent a trace from being saved.

- **Answer p95** uses the nearest ranked observation across successful chat and ask requests. An empty sample shows a dash. A clarification is a successful response and also counts toward unanswered questions.
- **Errors** count HTTP 4xx and 5xx responses in scope. Ingestion errors are the subset for uploads, indexing and reindexing. Pre-authentication failures appear only in service logs.
- **Cost** uses reported provider tokens and the three optional USD-per-million rates in [.env.example](.env.example) at request time. Missing usage or pricing for a metered call shows Unpriced. Estimates exclude infrastructure and unreported charges. Local embeddings have no API charge.
- **Limits** apply per process over a rolling minute. Login allows 30 attempts per connecting host, shared behind the local proxy. Model operations allow 120 POSTs per account. Hosted calls use a 30-second network timeout and one retry for HTTP 429 with a numeric delay of at most two seconds or a half-second default. A persistent provider limit returns 503. A local quota returns 429 with Retry-After.

The built-in dashboard uses PostgreSQL so existing workspace rules apply. Configure retention before long-running use. The 24-hour view does not delete data.

## Step 5E · Investigate an incident

The [eight incident reports](docs/incidents.md) include symptoms, scope, root cause, recovery and preventive checks. Run `LIVE_DB=1 uv run --locked python -m pytest -qs backend/tests/test_drills.py backend/tests/test_access.py` against the migrated local database. The tests isolate workspaces and remove their data afterward. The dashboard offers a suggested next check for each trace.

## Support workspace

1. **Upload a runbook.** Choose a Markdown file, UTF-8 text file or text-based PDF. Watch the indexing message and verify the filename, revision, passage count and model status. The API processes one upload synchronously. The first local embedding can take longer while weights download.
2. **Ask and verify.** Start a conversation and ask about a distinctive symptom. Expand the citation to read the stored excerpt and open the linked source. Copy the request ID to investigate a specific answer.
3. **Flag and revisit.** Choose Helpful or Flag incorrect. Click the selected rating again to clear it. Reload the conversation to verify the rating was saved. History groups independent searches. Earlier turns are not sent to the model as context.
4. **Correct the evidence.** Upload edited content under the same name to replace it. An identical upload preserves the revision. Reindex explicitly regenerates embeddings from stored text and creates a new revision. Reload an old chat to see superseded citations labeled as archived.
5. **Retire content.** Deleting a document removes its searchable records. Files on disk and historical conversation excerpts remain. Rerunning the seeder can restore bundled articles. Delete a conversation separately to remove its stored answers and feedback.

**Local use only.** Use synthetic material. PostgreSQL stores normalized index text, questions, answers, evidence snapshots and ratings. The original PDF binary is not retained. Hosted mode sends text to the provider.

Uploads are limited to 5 MiB, 50,000 normalized characters, 128 passages and 100 PDF pages. Password-protected PDFs and files with no selectable text require preprocessing. Blank pages are skipped while keeping the original page numbers. Re-upload legacy files once if reindexing is disabled. The bundled seeder backfills their stored text without replacing unchanged passages.

### Investigate two cases

Open the [evidence explorer](http://127.0.0.1:8000/demo) or [API documentation](http://127.0.0.1:8000/docs).

1. **Why is my Docker container restarting continuously?** Choose **Inspect top five**. Compare the Symptoms and Diagnosis sections. Choose **Ask**, open the linked revision, and verify the checks for exit code, OOM status and logs.
2. **Who approves our production changes?** The sample corpus contains no approval policy. Inspect the nearest passages, then choose **Ask**. Expect a clarification request with no citations.

## API

| Method and path | Input | Result |
| --- | --- | --- |
| GET /documents | None | Inventory, active model, revision and reindex availability |
| POST /documents/upload | Multipart field `file` | Extract and index .md, .txt or .pdf |
| POST /documents/{id}/reindex | `?revision=N` | Rebuild from retained text |
| DELETE /documents/{id} | `?revision=N` | Remove only the expected revision and its document history |
| POST /chat | `question` and `conversation_id` (UUID) | Persist the answer and return a request ID |
| GET /conversations | None | Recent threads |
| GET or DELETE /conversations/{id} | Thread UUID | Read or remove the thread |
| PUT /feedback/{request_id} | `feedback` set to helpful, incorrect or null | Update the rating |
| POST /documents | `source` and `markdown` | Stable document ID, revision and indexing status |
| POST /search | `question` and optional query parameter `strategy` | Up to five passages using guided, vector, hybrid or rerank |
| POST /tickets/search | `symptoms` and optional `evidence` | Up to five similar synthetic incidents |
| POST /escalations/draft | `symptoms` and optional `evidence`, `attempted`, `questions` | Editable handoff text |
| POST /ask | `question` | Answer, status and linked evidence |
| GET /sources/{chunk_id} | Passage ID | Plain text with path, revision, heading and body. Superseded IDs return 404 |
| GET /health | None | API liveness |
| GET /ready | None | Database connectivity and schema readiness |

Sign in through the browser before using the explorer on the same hostname. For scripts, use the in-memory cookie client below from the repository root. It prompts for credentials. The upload requires engineer or admin access.

```python
from backend.client import session
post = session()
print(post("documents", {"source": "worker.md", "markdown": "# Worker\n## Diagnosis\nInspect the worker queue depth."}))
print(post("search", {"question": "Why is my Docker container restarting continuously?"}))
print(post("ask", {"question": "Who approves our production changes?"}))
```

Use a simple filename with letters, digits, underscores or hyphens followed by .md. A matching filename updates the same document. Limits are 50,000 Markdown characters, 128 chunks and 1,500 question characters. Removing a local file does not delete an indexed document.

## How it works

```mermaid
flowchart LR
    U[Next.js workspace] --> A[FastAPI session and role checks]
    A --> B[Screen, mask and parse uploads]
    B --> C[Embed chunks]
    C --> D[(PostgreSQL + pgvector)]
    A --> E[Screen and embed query]
    E --> F[Scoped vector and keyword search]
    D --> F
    F --> G{Enough evidence?}
    G -->|No| H[Ask for clarification]
    G -->|Yes| I[Extract or generate]
    I --> J[Verify source IDs and link passages]
    H --> K[Request trace]
    J --> K
    K --> D
    D --> L[Scoped operations dashboard]
```

1. **Ingest.** [The indexer](backend/rag.py) checks the SHA-256 content hash and model. It preserves heading paths and splits each section into windows of up to 500 cl100k_base tokens with 75 tokens of overlap, adjusted at UTF-8 boundaries.
2. **Replace safely.** Embedding happens before the write transaction. A per-document lock and revision check protect concurrent updates. New chunks replace old ones atomically. Old revision metadata remains, while previous passage links expire.
3. **Retrieve.** The query uses the same embedding model as its candidates. The default combines pgvector cosine ranking with PostgreSQL full-text search using reciprocal rank fusion. It preserves the top vector source and promotes its Diagnosis passage when available. Use `/search?strategy=vector` for the original ranking.
4. **Answer.** The leading cosine cutoff is 0.60 locally, 0.67 for guided local runbooks named rb-*, or 0.35 with OpenAI. The answer uses passages from the leading document within the top five. Local mode prioritizes Diagnosis and quotes up to two passages. OpenAI mode accepts only citation IDs from the supplied evidence. Unknown IDs fail closed with 502. Missing evidence leads to clarification.

### Provider choices

| Setting | Local default | OpenAI opt-in |
| --- | --- | --- |
| RAG_PROVIDER | local | openai |
| Embedding model | BAAI/bge-small-en-v1.5 via FastEmbed | text-embedding-3-small |
| Answer | Extracted passages | Responses API, default gpt-4.1-mini |
| Data flow | Local inference after model download | Article text, questions and selected passages sent to OpenAI, with API usage charges |

To opt in, set `RAG_PROVIDER=openai` and `OPENAI_API_KEY` in the ignored .env file. Optionally set `OPENAI_CHAT_MODEL` to a compatible model supporting structured responses. Restart the server and rerun the uploader after changing providers. The index stores one active model per article. Reindex again when switching back.

Local vectors are padded from 384 to 1,536 dimensions with zeros, preserving cosine similarity. Local model tokenization differs from the chunk tokenizer and can truncate long inputs. Similarity is a ranking signal. Thresholds are provisional and a valid citation ID does not guarantee that every claim follows from the source.

## Tests and evaluation

```sh
uv run --locked python -m pytest -q
LIVE_DB=1 uv run --locked python -m pytest -q
uv run --locked python -m evaluations.check
```

The first command skips database cases. The second runs the full suite including failed-update rollback, duplicates, invalid citations and provider timeouts. [CI](.github/workflows/foundation.yml) uses a real pgvector database and mocked model calls. The last command requires a running API and indexed examples. In OpenAI mode it makes billable requests.

| Local smoke check | Observed on the 70-document corpus |
| --- | --- |
| Expected section in the top five | 50 of 50 answerable questions |
| Clarification on unsupported questions | 2 of 2 |

These [questions](evaluations/questions.json) closely resemble the article titles. The results verify the sample setup. They do not estimate general accuracy, answer faithfulness or hosted model performance.

### Workspace verification

With both servers running in local mode, run these commands from the project root.

```sh
cd frontend
npx playwright install chromium --only-shell
cd ..
uv run --locked python -m backend.browser_tests
```

The [browser tests](frontend/tests/workspace.spec.ts) upload a synthetic runbook, inspect a citation, flag an answer, reload history, reindex and remove the document, and verify that deletion hides the saved answer. A second test checks mobile navigation and a rejected empty upload. A third exercises synthetic ticket lookup and draft editing. A fourth verifies member registration and sign-out. A fifth follows an approval question to its trace. To recreate the video in a disposable workspace, run `uv run --locked python -m backend.browser_tests --demo`. This overwrites the demo recording.

CI runs Ruff, backend tests with an 80% coverage floor, a 102-question replay with frozen BGE vectors, an outage drill and the Next.js build. The [evaluation notes](docs/decisions.md) distinguish CI from live inference and browser tests.

Two integration failures are covered by regression tests. A hash-prefixed TXT log originally produced HTTP 422 because Markdown parsing consumed every line as a heading. Plain text now keeps literal lines and PDF extraction preserves page boundaries. A second SQL call in the readiness handler broke the single-query check. The updated probe resolves both schemas in one statement. See [workspace troubleshooting](docs/workspace.md) for reproduction steps.

## Retrieval regressions

Expanding from 10 to 50 runbooks exposed two failures even though the API and database remained healthy. The first expanded run found **49/50** expected diagnosis sections and requested clarification on **1/2** unsupported questions. After two article edits and reindexing, the same checks returned **50/50** and **2/2**.

| Symptom | Evidence from a local replay | Correction |
| --- | --- | --- |
| “Why is a TCP connection refused immediately?” missed the diagnostic commands | The original diagnosis ranked fourth with the timeout article excluded and eighth with it included. Its score stayed at 0.722. | [Explain active rejection before the listener check](data/articles/tcp.md#diagnosis). The revised diagnosis reached rank three at 0.841. |
| “Who approves our production changes?” returned unrelated release instructions | A generic rollout paragraph scored 0.600709, just above the local 0.60 cutoff. The corpus contains no approval policy. | [Describe the failed ReplicaSet and readiness checks](data/articles/k8s-rollout.md#resolution). The strongest remaining match scored 0.585917 and the API requested clarification. |

### Reproduce and investigate

With the local provider, running API and bundled index from Quick start, run these commands from the repository root.

```sh
uv run --locked python -m evaluations.check
uv run --locked python -m evaluations.replay
```

The [replay](evaluations/replay.py) excludes the new rb- runbooks to isolate the historical 50-article baseline. It verifies the two earlier article hashes, computes their local embeddings and compares rankings in a temporary PostgreSQL table. It leaves the active index unchanged. The 49-guide comparison isolates the timeout article's effect. It is a controlled experiment, distinct from the original ten-guide baseline. Scores may vary slightly across environments.

For future edits, save the evaluation output **before** uploading changes. Run `uv run --locked python -m backend.seed` and repeat the same questions. Review every `MISS` in the report. The script prints misses without failing the process.

1. In [/demo](http://127.0.0.1:8000/demo), compare **Inspect top five** with **Ask**. Record the source, revision, heading, score and answer status.
2. If the expected passage fell out of the top five, inspect the competing sections and clarify the diagnostic distinction. If an unsupported question received an answer, check the top score and whether the source actually contains the requested fact.
3. Reindex the smallest justified edit and rerun both positive and unsupported cases. Check the cited text. A valid link alone cannot establish correctness.

The fixes kept the model, cutoff and question labels fixed. These are regression checks on known examples. Use separate, unseen paraphrases and unsupported questions before changing thresholds or estimating general accuracy.

## Operations

Try a local outage with the API still running.

```sh
docker compose stop db
curl -i http://127.0.0.1:8000/health  # 200
curl -i http://127.0.0.1:8000/ready   # 503
docker compose up -d --wait
curl -i http://127.0.0.1:8000/ready   # 200
```

See the [readiness runbook](docs/readiness.md) for database diagnosis. For model errors check provider selection, model availability and network access. A 504 indicates a provider timeout. A 409 indicates a concurrent article change. Review the current article before retrying. To stop, press Ctrl+C in both server terminals and run `docker compose down`. Keep the named volume to retain the index.

## Roadmap

| Step | Purpose | Verification |
| --- | --- | --- |
| 1 · Foundation | Separate API and database health | Simulate an outage and verify recovery |
| 2 · Retrieval and answers | Connect source revisions to verifiable answers | Inspect ranked passages and replace stale advice |
| 3 · Workspace | Manage uploads, history and feedback | Follow a reported answer to its source |
| 4 · Quality | Compare hybrid retrieval and reranking | Measure held-out recall, citations, abstention, cost and latency |
| 5A · Access | Enforce workspace, account and document boundaries | Test revoked access and tenant isolation |
| 5B · Guardrails | Check evidence authority and mask sensitive values | Replay unsupported questions and benign lookalikes |
| 5C–5E · Operations | Add tracing, monitoring and incident response | Trace failures by request ID and verify recovery |
| 6 · Deployment | Package a tested revision and document rollback | Reproduce an incident and restore service |

Distributed rate limits, account recovery and external alerting remain future work. Keep the demo private.
