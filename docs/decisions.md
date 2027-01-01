# Architecture decisions and validation

## Evidence, identity and operations

**One database for the demo.** PostgreSQL combines vector ranking, text search, permissions, feedback and traces. One workspace predicate can be used in both retrieval queries. A database outage also affects telemetry. Structured warnings give operators a fallback for failed request IDs. A production rollout needs an independent log destination and retention controls.

**First-party dashboard.** The workspace reuses the existing session and administrator checks. Engineers see their own traces. Administrators see traces in the same tenant. No hosted observability platform receives questions or excerpts. Route templates, IDs, scores, timings and usage metadata still warrant restricted access. The dashboard covers requests with recorded evidence and cannot replace external availability checks.

**Local extraction by default.** The sample returns passages verbatim and supports a zero-API-cost demonstration. The hosted adapter is tested with fabricated SDK responses. It has no measured live quality or billing result. Citation ID validation cannot guarantee that the text supports a claim.

**Reproducible delivery.** CI packages the tested commit only after the backend and frontend jobs pass. Promotion to a host is explicit. The archive contains source and lockfiles. Dependencies and model data still require installation. A human selects the host, reviews cloud costs and checks that the database can be recovered.

## Release measurements

| Check | Observed result | Scope |
| --- | --- | --- |
| Pytest | 45 passed, 88% statement coverage | PostgreSQL with pgvector, tests excluded from coverage |
| Playwright | 5 passed | Local Chromium, production Next.js build and temporary accounts |
| Holdout replay | 16/16 found, 15/16 strictly cited, 4/4 correct abstentions | Known examples after approval fix |
| Warm API latency | p50 64.6 ms, p95 79.0 ms, max 85.5 ms | 60 sequential loopback requests |
| Recovery | Live 200, ready 503 during outage, ready 200 after restart | Separate Compose project |
| Scratch restore | 70 documents, 220 embeddings | Custom dump restored to an empty database |

The strict citation selection rate was 93.75%. The HTTP 504 response chose a related deadline runbook. This metric measures label agreement. Claim-level faithfulness and citation support still require independent review. The test set does not establish a general production accuracy or availability guarantee.

### Two ways to evaluate

- [CI](../evaluations/ci.py) replays frozen 384-dimensional BGE embeddings for the bundled passages and questions. It looks up each input by SHA-256 digest, pads to the schema dimension and reruns ingestion, SQL ranking and answer decisions. It requires an empty disposable database. Recreate the fixture with `uv run --locked python -m evaluations.ci --refresh` using the local model. Review corpus, label and metric changes before replacing an accepted baseline. The fixture cannot detect an inference-service outage.
- Run `uv run --locked python -m evaluations.guardrails` on the seeded local workspace for live local embeddings. Compare sample scores and ranks with the frozen replay. Small numerical differences can occur with different batch sizes. The approval passage scored 0.74661 in the frozen replay and 0.74669 in the local run. Both clarified.

### Measure answer latency

Run `uv run --locked python -m evaluations.latency` from the same release and environment as the API. It creates a temporary viewer, checks the local provider and visible document count, warms the model once, then repeats 20 holdout questions three times. It times HTTP responses including authorization, embedding, SQL, extraction and trace writes. The account and its traces are removed afterward. The recorded run used a macOS host with a separate Colima database seeded from the CI fixture and live local BGE query embeddings. The sample excludes login, cold model initialization, simultaneous users and browser rendering.

### Installation failure reproduced

A release extracted under a temporary path had all four SQL files on the host. Inside the Colima container the initialization directory was empty. PostgreSQL passed its connectivity check but the second migration reported a missing documents table. The installer now inspects the foundation tables and streams SQL through stdin if the base schema is absent. It refuses a partial base and reruns additive migrations. A second migration pass, the proxy checks and the restored database counts verified recovery.
