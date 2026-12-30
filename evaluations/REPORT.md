# Retrieval experiment · Step 4

**Keep guided hybrid retrieval for the local assistant.** On development questions it found 23 of 24 labeled sections and cited 19. Vector search found 21 and cited 18. The cross-encoder took considerably longer and cited fewer expected sections on that split. It remains available for comparison.

The experiment uses 50 troubleshooting articles and 20 triage runbooks, totaling 220 passages. The 100 synthetic tickets are searched separately. They cannot influence article ranking or supply fabricated evidence to the assistant.

## Results

Each positive case has one expected heading. **Found** means that heading appeared among the five retrieved passages. **Cited** means it also appeared among the final answer's selected sources. **Declined** counts unsupported cases where the assistant requested clarification. MRR@5 is the mean reciprocal position of the first expected heading, with zero credit for a miss. None of these measures scores the factual accuracy of generated prose.

### Development · 24 answerable and 6 unsupported

| Strategy | Found | Cited | Declined | MRR@5 | Median | P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Vector | 21 | 18 | 4 | .318 | 24 ms | 39 ms |
| Hybrid | 21 | 17 | 4 | .420 | 38 ms | 46 ms |
| Hybrid + cross-encoder | 21 | 14 | 4 | .335 | 569 ms | 761 ms |
| Guided hybrid | 23 | 19 | 6 | .493 | 39 ms | 46 ms |

The development run informed the choice of guided retrieval and the runbook threshold. The original 52 title-based checks remained a separate regression suite. We fixed the configuration before scoring the following questions.

### Held-out · 16 answerable and 4 unsupported

| Strategy | Found | Cited | Declined | MRR@5 | Median | P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Vector | 14 | 13 | 1 | .408 | 23 ms | 26 ms |
| Hybrid | 16 | 14 | 2 | .515 | 39 ms | 43 ms |
| Hybrid + cross-encoder | 16 | 14 | 3 | .484 | 562 ms | 643 ms |
| Guided hybrid | 16 | 15 | 3 | .562 | 52 ms | 72 ms |

The guided configuration gained two expected citations compared with vector search at about 29 ms additional median retrieval time. The small sample makes latency and abstention estimates sensitive to individual cases. Each unsupported question accounts for 25 percentage points. Questions were authored for this project and share topics with the corpus. Use new examples for subsequent tuning.

[Development labels](development.json) · [Held-out labels](holdout.json) · [Development results by question](results/development.json) · [Held-out results by question](results/holdout.json)

## What changed and why

1. **Vector** takes the five highest cosine similarities from pgvector.
2. **Hybrid** combines 20 vector hits with up to 20 PostgreSQL full-text hits. English lexemes are joined with OR, allowing a rare error token to match alongside unrelated words. PostgreSQL ranks text using ts_rank_cd. Each candidate earns 1/(60 + rank) from each list that contains it. Rank starts at one. The five highest sums survive.
3. **Rerank** applies a local MiniLM cross-encoder to the same hybrid top ten. The model reads each query and passage together. It reorders these candidates before selection. Compare this row against hybrid to isolate the second-stage model.
4. **Guided** preserves the top vector match and promotes a Diagnosis section from that document if present in the candidate union. Remaining slots use fusion order with duplicate IDs removed. The local answer gate requires cosine similarity of at least 0.67 when the leading document has the reserved rb- prefix. Ordinary articles retain 0.60. This is an application heuristic. The guided row evaluates both changes together.

For each strategy, the gate uses the first returned passage's original cosine. RRF and cross-encoder scores have different scales. They are used only for ordering. The local selector keeps up to two excerpts from the leading document.

## Regression investigation

Before adding runbooks, the original suite passed 50/50 positive and 2/2 unsupported cases. On the larger corpus vector search returned 49/50 and 0/2.

**Missing diagnosis.** Ask “Why does the knowledge base still return obsolete troubleshooting advice?” Vector search returned Symptoms, Escalation and Resolution from rag-stale.md, followed by the new stale-advice runbook and a citation troubleshooting passage. The older diagnosis scored about 0.691, below the fifth candidate at 0.695. Guided retrieval restored Diagnosis to second place by looking beyond the first five. Its cosine stayed the same.

**Unsupported policy answers.** The access runbook reached about 0.607 on the approval question and the deadline runbook reached 0.615 on the ACME contract question. These scores exceeded the earlier global 0.60 threshold. Development questions also exposed weak runbook matches up to 0.658. A provisional 0.67 runbook cutoff recovered the two original clarifications. Other users' valid runbook questions near that boundary could be missed.

The full legacy suite returned to 50/50 and 2/2. To inspect the same query with both strategies, run this against the seeded local API.

```sh
for strategy in vector guided; do
  curl -fsS "http://127.0.0.1:8000/search?strategy=$strategy" \
    -H 'Content-Type: application/json' \
    -d '{"question":"Why does the knowledge base still return obsolete troubleshooting advice?"}' \
    | uv run --locked python -c 'import json,sys
for h in json.load(sys.stdin):
    print(h["source"], h["heading"].split(" > ")[-1], round(h["score"], 3))'
done
```

## Remaining failure cases

- **Source selection.** For HTTP 504 on slow exports, the expected net-504 diagnosis was in the top five. The assistant quoted rb-deadline instead. That runbook may also be useful. The strict label still counts a citation miss.
- **Authority mismatch.** “Which manager can approve a Kubernetes production deployment?” returned a Kubernetes Service passage at 0.747. The passage has no information about approval authority. The current threshold cannot decide whether a source establishes a specific fact. This remains an unsupported answer.
- **Development misses.** The database write question missed pg-locks Diagnosis entirely. ENOSPC, SQLSTATE 53300, 502 and a TCP timeout found the labeled passage but selected a different leading document. These cases warrant examining selection across documents and exact error identifiers.

## Reproduce the comparison

Use the clean bundled local corpus with PostgreSQL running and the local provider selected. The benchmark checks source hashes against the database, performs one warm-up per strategy and measures one sequential pass per split. Timings cover local query embedding, database access, fusion and optional reranking. They exclude cold model downloads, answer assembly, HTTP and browser rendering. Each run stores its per-case latency, rank, top label, cosine, selected labels and decision. A null rank on an answerable case means the section was missed.

```sh
uv run --locked python -m evaluations.benchmark --split development --output /tmp/development.json
uv run --locked python -m evaluations.benchmark --split holdout --output /tmp/holdout.json
```

The first reranker run downloads weights. The local runs incurred **$0 in hosted model fees**. Machine time and electricity are excluded. No customer tickets or hosted generation calls were used.

| Setting | Observed value |
| --- | --- |
| Embeddings | BAAI/bge-small-en-v1.5, Qdrant ONNX cache revision aa8f8b060edb00e03bfdd08813a2949946c8ba55 |
| Reranker | Xenova/ms-marco-MiniLM-L-6-v2, cache revision a09144355adeed5f58c8ed011d209bf8ee5a1fec |
| Runtime | FastEmbed 0.10.0, ONNX Runtime 1.32.0, two threads per model, Apple Silicon |
| Chunking | cl100k_base, tiktoken 0.14.0, 500 tokens with 75 overlap within each section |
| Database | PostgreSQL 17 with pgvector, exact cosine and on-demand full-text ranking |

The recorded model revisions describe the local cache at evaluation time. Downloads are selected by model name. A future runtime or model revision may produce different scores. Results are snapshots rather than release guarantees.
