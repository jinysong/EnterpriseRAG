# EnterpriseRAG

**Investigate an incident, inspect the evidence, and verify the advice.**

A Docker container restarts after a release. The last exit code is 137. Should you increase its memory limit? The [restart guide](data/articles/docker-restarts.md#diagnosis) explains why that number alone is inconclusive and which logs and container state to collect first.

EnterpriseRAG turns Markdown runbooks into searchable evidence. You can inspect the five nearest passages independently of the answer, open each cited passage, and verify that updating a guide removes stale advice.

**Step 2 of 6 · Working retrieval API** — FastAPI, PostgreSQL 17, pgvector and ten troubleshooting guides. Local mode uses real semantic embeddings and returns verbatim excerpts. Optional OpenAI mode generates answers with validated source IDs. The local demo needs no API key.

[Quick start](#quick-start) · [API](#api) · [How-it-works](#how-it-works) · [Tests](#tests-and-evaluation) · [Operations](#operations)

## Quick start

Use Python 3.12–3.14, uv, Docker with Compose and a POSIX shell. Run commands from the repository root. The initial installation needs network access for dependencies, container images, tokenizer data and local model weights. Allow extra time on the first upload.

### 1. Prepare the project

```sh
git clone https://github.com/jinysong/EnterpriseRAG.git
cd EnterpriseRAG
uv sync --locked
(umask 077; test -e .env || echo "POSTGRES_PASSWORD=$(openssl rand -hex 24)" > .env)
```

For an existing checkout, skip cloning, keep the current database password and sync the updated lockfile. See [.env.example](.env.example) for options. The API binds to loopback. Use synthetic content in this single-tenant demo.

### 2. Start the database and API

If using Colima on macOS, start the Docker runtime with `colima start --profile enterpriserag` first. With standalone Compose use `docker-compose` in place of `docker compose`.

```sh
docker compose up -d --wait
LIVE_DB=1 uv run --locked python -m pytest -q
uv run --locked uvicorn backend.main:app
```

The [migration](infrastructure/migrations/001_foundation.sql) runs automatically on an empty volume. Step 2 reuses the Step 1 schema. Leave the server running.

### 3. Index the runbooks

In a second terminal at the project root, run the uploader.

```sh
uv run --locked python -m backend.seed
```

This calls POST /documents for each Markdown file. The bundled guides currently produce 40 passages. Run the command again to see `unchanged`. An empty database can be ready before the first upload.

### 4. Investigate two cases

Open the [evidence explorer](http://127.0.0.1:8000/demo) or [API documentation](http://127.0.0.1:8000/docs).

1. **Why is my Docker container restarting continuously?** Choose **Inspect top five**. Compare the Symptoms and Diagnosis sections. Choose **Ask**, open the linked revision, and verify the checks for exit code, OOM status and logs.
2. **Who approves our production changes?** The sample corpus contains no approval policy. Inspect the nearest passages, then choose **Ask**. Expect a clarification request with no citations.

## API

| Method and path | Input | Result |
| --- | --- | --- |
| POST /documents | `source` and `markdown` | Stable document ID, revision and indexing status |
| POST /search | `question` | Up to five passages ordered by cosine similarity |
| POST /ask | `question` | Answer, status and linked evidence |
| GET /sources/{chunk_id} | Passage ID | Plain text with path, revision, heading and body. Superseded IDs return 404 |
| GET /health | None | API liveness |
| GET /ready | None | Database connectivity and schema readiness |

```sh
curl -sS http://127.0.0.1:8000/documents -H 'Content-Type: application/json' \
  -d '{"source":"worker.md","markdown":"# Worker\n## Diagnosis\nInspect the worker queue depth."}'
curl -sS http://127.0.0.1:8000/search -H 'Content-Type: application/json' \
  -d '{"question":"Why is my Docker container restarting continuously?"}'
curl -sS http://127.0.0.1:8000/ask -H 'Content-Type: application/json' \
  -d '{"question":"Who approves our production changes?"}'
```

Use a simple filename with letters, digits, underscores or hyphens followed by .md. A matching filename updates the same document. Limits are 50,000 Markdown characters, 128 chunks and 1,500 question characters. Removing a local file does not delete an indexed document.

## How it works

```mermaid
flowchart LR
    A[Markdown] --> B[Hash and parse headings]
    B --> C[Embed chunks]
    C --> D[(PostgreSQL + pgvector)]
    Q[Question] --> E[Embed query]
    E --> F[Top five]
    D --> F
    F --> G{Enough evidence?}
    G -->|No| H[Ask for clarification]
    G -->|Yes| I[Extract or generate]
    I --> J[Verify source IDs and link passages]
```

1. **Ingest.** [The indexer](backend/rag.py) checks the SHA-256 content hash and model. It preserves heading paths and splits each section into windows of up to 500 cl100k_base tokens with 75 tokens of overlap, adjusted at UTF-8 boundaries.
2. **Replace safely.** Embedding happens before the write transaction. A per-document lock and revision check protect concurrent updates. New chunks replace old ones atomically. Old revision metadata remains, while previous passage links expire.
3. **Retrieve.** The query uses the same embedding model as its candidates. PostgreSQL computes exact cosine similarity. Search exposes the raw top five even for weak matches.
4. **Answer.** A first-pass threshold of 0.60 locally or 0.35 with OpenAI gates the strongest result. The answer uses passages from the leading document within the top five. Local mode prioritizes Diagnosis and quotes up to two passages. OpenAI mode accepts only citation IDs from the supplied evidence. Unknown IDs fail closed with 502. Missing evidence leads to clarification.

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
uv run --locked python evaluations/check.py
```

The first command skips two database cases. The second runs all 15 checks including failed-update rollback, duplicates, invalid citations and provider timeouts. [CI](.github/workflows/foundation.yml) uses a real pgvector database and mocked model calls. The last command requires a running API and indexed examples. In OpenAI mode it makes billable requests.

| Local smoke check | Observed on the ten bundled guides |
| --- | --- |
| Expected section in the top five | 10 of 10 answerable questions |
| Clarification on unsupported questions | 2 of 2 |

These [questions](evaluations/questions.json) closely resemble the article titles. The results verify the sample setup. They do not estimate general accuracy, answer faithfulness or hosted model performance.

## Operations

Try a local outage with the API still running.

```sh
docker compose stop db
curl -i http://127.0.0.1:8000/health  # 200
curl -i http://127.0.0.1:8000/ready   # 503
docker compose up -d --wait
curl -i http://127.0.0.1:8000/ready   # 200
```

See the [readiness runbook](docs/readiness.md) for database diagnosis. For model errors check provider selection, model availability and network access. A 504 indicates a provider timeout. A 409 indicates a concurrent article change. Review the current article before retrying. To stop, press Ctrl+C in the API terminal and run `docker compose down`. Keep the named volume to retain the index.

## Roadmap

| Step | Purpose | Verification |
| --- | --- | --- |
| 1 · Foundation | Separate API and database health | Simulate an outage and verify recovery |
| 2 · Retrieval and answers | Connect source revisions to verifiable answers | Inspect ranked passages and replace stale advice |
| 3 · Workspace | Add upload management, conversation history and feedback | Follow a reported answer to its source |
| 4 · Quality | Compare hybrid retrieval and reranking | Measure held-out recall, faithfulness, cost and latency |
| 5 · Access and operations | Enforce permissions and add redacted tracing | Test revoked access and tenant isolation |
| 6 · Deployment | Automate releases, recovery and rollback | Reproduce an incident and restore service |

Authentication, tenant isolation and production monitoring remain future work. Keep this version local.
