"""Run from project root with python -m evaluations.benchmark --split development."""

import argparse
import hashlib
import json
from importlib.metadata import version
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter

from backend import main, providers, rag, ranking

ROOT = Path(__file__).resolve().parent


def label(hit):
    return hit["source"] + "#" + hit["heading"].split(" > ")[-1].lower()


def evaluate(split, modes=ranking.MODES):
    cases = json.loads((ROOT / f"{split}.json").read_text())
    with main.connect() as db:
        corpus = db.execute(
            """SELECT DISTINCT d.source_path,v.content_hash
        FROM documents d JOIN document_versions v ON d.id=v.document_id JOIN chunks c ON v.id=c.version_id
        JOIN embeddings e ON c.id=e.chunk_id WHERE d.tenant='local' AND e.model=%s ORDER BY 1""",
            (providers.LOCAL,),
        ).fetchall()
    expected = sorted(
        (p.name, hashlib.sha256(p.read_text().encode()).hexdigest())
        for folder in ["articles", "runbooks"]
        for p in (ROOT.parent / "data" / folder).glob("*.md")
    )
    if corpus != expected:
        raise SystemExit("Use the clean seeded local corpus with no extra documents.")
    report = {
        "split": split,
        "articles_and_runbooks": len(corpus),
        "corpus_sha256": hashlib.sha256(json.dumps(corpus).encode()).hexdigest(),
        "embedding": providers.LOCAL,
        "cross_encoder": ranking.RERANKER,
        "versions": {
            pkg: version(pkg) for pkg in ["fastembed", "onnxruntime", "tiktoken"]
        },
        "chunk_tokens": 500,
        "overlap": 75,
        "provider_cost_usd": 0,
        "experiments": {},
    }
    for mode in modes:
        rag.search(main.connect, "warm up", providers.LOCAL, mode)
        rows = []
        for case in cases:
            start = perf_counter()
            hits = rag.search(main.connect, case["question"], providers.LOCAL, mode)
            ms = round(1000 * (perf_counter() - start), 2)
            answer = rag.answer(case["question"], hits, providers.LOCAL)
            labels = [label(h) for h in hits]
            target = case["source"]
            rows.append(
                {
                    **case,
                    "ms": ms,
                    "rank": labels.index(target) + 1 if target in labels else None,
                    "selected": [label(h) for h in answer["sources"]],
                    "top": labels[0],
                    "cosine": round(hits[0]["score"], 5),
                    "decision": answer["status"],
                }
            )
        pos = [r for r in rows if r["source"]]
        neg = [r for r in rows if not r["source"]]
        times = sorted(r["ms"] for r in rows)
        stats = {
            "found": sum(bool(r["rank"]) for r in pos),
            "cited": sum(r["source"] in r["selected"] for r in pos),
            "positive": len(pos),
            "abstained": sum(r["decision"] == "clarify" for r in neg),
            "negative": len(neg),
            "mrr5": round(sum(1 / r["rank"] for r in pos if r["rank"]) / len(pos), 3),
            "median_ms": round(median(times), 2),
            "p95_ms": times[ceil(0.95 * len(times)) - 1],
        }
        print(mode, stats, flush=True)
        report["experiments"][mode] = {"summary": stats, "cases": rows}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--split", choices=["development", "holdout", "questions"], required=True
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = evaluate(args.split)
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + "\n")
