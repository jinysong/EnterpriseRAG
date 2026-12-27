# EnterpriseRAG

**From incident symptoms to verifiable troubleshooting steps.**

A container restarts every thirty seconds. The last exit code is 137. Was the process killed because it ran out of memory? That number alone cannot tell us. The [restart guide](data/articles/docker-restarts.md#diagnosis) shows which container state and logs to inspect before recommending a change.

EnterpriseRAG is a knowledge base for investigations like this one. The goal is to retrieve the relevant section of a runbook, explain what the evidence supports, and ask for missing details when a diagnosis would be premature. Each recommendation should lead back to the exact document revision that informed it.

**Current release · Step 1 of 6** — A local FastAPI service, PostgreSQL with pgvector, ten troubleshooting guides, and twelve labeled questions. You can run a database failure drill today. Ingestion, search, and generated answers are planned for step 2. No model key is required.

## Run locally

Use Python 3.12–3.14, uv, Docker with Compose, and a POSIX shell. Run commands from the repository root. If your installation provides standalone Compose, substitute `docker-compose` for `docker compose`.

### 1. Reproduce the environment

```sh
git clone https://github.com/jinysong/EnterpriseRAG.git
cd EnterpriseRAG
uv sync --locked
uv run --locked python -m pytest -q
```

The lockfile pins the dependency graph. Five checks run offline after installation. The live database check skips until explicitly enabled.

### 2. Initialize storage

```sh
(umask 077; test -e .env || echo "POSTGRES_PASSWORD=$(openssl rand -hex 24)" > .env)
docker compose up -d --wait
LIVE_DB=1 uv run --locked python -m pytest -q
```

The generated password stays in the ignored local environment file. See [.env.example](.env.example) for available settings. PostgreSQL listens on loopback port 55432 by default. The [initial migration](infrastructure/migrations/001_foundation.sql) runs on the first start of an empty volume. The live test checks the schema and computes a known vector distance. Expect six passing tests.

### 3. Start the API

```sh
uv run --locked uvicorn backend.main:app
```

Open [interactive API docs](http://127.0.0.1:8000/docs) or run these requests from another terminal.

```sh
curl -i http://127.0.0.1:8000/health
curl -i http://127.0.0.1:8000/ready
```

| Probe | Expected | What it establishes |
| --- | --- | --- |
| GET /health | 200 alive | The API process can respond independently of PostgreSQL. |
| GET /ready | 200 ready | The API can connect and resolve the tables and vector function. An empty corpus can still be ready. |
| GET /ready | 503 unavailable | The reason field distinguishes missing configuration, database failure, and missing schema. |

### 4. Reproduce a dependency failure

Stop only the local database. The process should stay alive and report that it cannot serve database requests. Restore the dependency and verify recovery without restarting the API.

```sh
docker compose stop db
curl -i http://127.0.0.1:8000/health  # 200
curl -i http://127.0.0.1:8000/ready   # 503 database_unavailable
docker compose up -d --wait
curl -i http://127.0.0.1:8000/ready   # 200
```

If recovery fails, follow the [readiness runbook](docs/readiness.md). To finish, stop Uvicorn with Ctrl+C and run `docker compose down`. The named volume retains data.

## How evidence will travel through the system

```mermaid
flowchart LR
    A[Markdown guide] --> B[Document version]
    B --> C[Section and chunk]
    C --> D[Embedding]
    Q[Question] --> R[Retrieve permitted passages]
    D --> R
    R --> E{Enough evidence?}
    E -->|Yes| F[Answer with source links]
    E -->|No| G[Ask for details or escalate]
```

The schema separates document identity from content changes. A revision records a content hash. Each chunk stores its heading and position within that revision. Each embedding records its model and uses 1,536 dimensions. Changing dimensions requires a schema change and reindexing. The tenant field records ownership. Access enforcement is still pending, so use synthetic data only.

## Delivery plan

| Step | What changes | How to verify it |
| --- | --- | --- |
| 1 · Foundation | Establish a reproducible service and a labeled corpus before introducing model behavior. | Run the outage drill and validate every source anchor. |
| 2 · Retrieval and answers | Split Markdown by heading, embed changed sections, inspect the top five matches, then ground answers in those passages. | Ask about restart loops and inspect the citation. Ask about an undocumented policy and expect abstention. |
| 3 · Workspace | Add uploads, indexing status, source previews, and feedback so readers can report a wrong answer. | Replace a guide and verify the next answer cites the new revision. |
| 4 · Retrieval quality | Compare vector search with keyword search and reranking on held-out incidents. | Report recall at five, citation accuracy, latency, and cost on the same questions. |
| 5 · Access and operations | Enforce permissions before retrieval, redact traces, and correlate failures by request ID. | Test revoked access and cross-tenant queries. Trace a failed request without exposing document text. |
| 6 · Deployment | Automate release checks, document rollback, and simulate provider failures. | Reproduce an incident, restore service, and record evidence and preventive actions. |

## Explore the evidence

Start with [Docker restarts](data/articles/docker-restarts.md), [Linux inode exhaustion](data/articles/linux-disk.md), [DNS failures](data/articles/dns.md), or [Kubernetes image pulls](data/articles/k8s-image.md). Substitute real resource names for the examples and redact sensitive output before sharing it.

The [evaluation cases](evaluations/questions.json) pair questions with expected headings. A null source means the corpus cannot answer the question. The [tests](backend/tests/test_foundation.py) check that labels resolve and probes behave correctly. Retrieval accuracy remains unmeasured until search is implemented.
